"""Replay synthetic telemetry on an isolated QA locker. No device commands."""
import json
import os
from pathlib import Path
import subprocess
import time

from check_qa import BASE, RUN, check, http, rows, sql


ROOT = Path(__file__).resolve().parent
BROKER = "campushub-qa-mosquitto"


def main():
    if sql("select current_database()") != "campushub_qa":
        raise RuntimeError("Expected isolated QA database")
    for name in [BROKER, "campushub-qa-backend", "campushub-qa-postgres"]:
        project = subprocess.check_output([
            "docker", "inspect", "--format", '{{index .Config.Labels "com.docker.compose.project"}}', name
        ], text=True).strip()
        if project != "campushub-qa":
            raise RuntimeError("Unexpected Docker project")
    env = {k: v for k, v in os.environ.items() if not k.startswith("MQTT_")}
    config = subprocess.check_output([
        "docker", "compose", "--env-file", ".env.qa", "-p", "campushub-qa", "-f", "docker-compose.yml",
        "-f", "compose.qa.yml", "config", "--format", "json"
    ], cwd=ROOT, env=env)
    settings = json.loads(config)["services"]["backend"]["environment"]
    auth = f"-u {settings['MQTT_USERNAME']}\n-P {settings['MQTT_PASSWORD']}\n"
    locker = int(sql("""insert into lockers(code,name,location,status,created_at,updated_at)
        values ('QA-MQTT-ONLY','QA MQTT','QA','MAINTENANCE',now(),now())
        on conflict(code) do update set updated_at=now()
        where lockers.name='QA MQTT' and lockers.status='MAINTENANCE' returning id"""))

    def publish(topic, payload):
        # Pass broker options on stdin so no passwords appear on the command line.
        subprocess.run(["docker", "exec", "-i", BROKER, "mosquitto_pub", "-o", "/dev/stdin",
                        "-h", "127.0.0.1", "-p", "1883", "-q", "1",
                        "-t", f"campushub/lockers/{locker}/{topic}", "-m", json.dumps(payload)],
                       input=auth.encode(), check=True, timeout=10)

    def wait_for(label, field, query, expected, repeat=None):
        deadline = time.monotonic() + 45
        while True:
            if repeat:
                repeat()
            actual = sql(query)
            if actual == expected or time.monotonic() > deadline:
                break
            time.sleep(1)
        check(label, field, expected, actual, actual == expected)

    state = f"select mqtt_online,firmware_version from lockers where id={locker}"
    event_id = f"qa-{RUN}"
    event = dict(eventId=event_id, eventType="OFFLINE_ACTION_SYNC", actionType="BUYER_PICKUP",
                 compartmentCode="QA", weightKg=0.0, occurredAt=int(time.time()))
    count = f"select count(*) from locker_offline_events where locker_id={locker} and event_id='{event_id}'"
    try:
        publish("status", {"online": True, "fw": RUN})
        wait_for("Báo trực tuyến", "mqtt_online và phiên thử", state, "t|" + RUN)
        publish("events", event)
        wait_for("Ghi sự kiện lần đầu", "Số dòng theo eventId", count, "1")
        publish("status", {"online": False})
        wait_for("Báo ngoại tuyến", "mqtt_online và phiên thử", state, "f|" + RUN)
        fallback = {**event, "eventId": event_id + "-http"}
        endpoint = f"{BASE}/api/v1/kiosk/lockers/{locker}/events/sync"
        try:
            subprocess.run(["docker", "stop", BROKER], check=True, timeout=60)
            for label, batch, expected in [
                ("Đồng bộ HTTP khi broker dừng", [fallback], (1, 0)),
                ("Gửi lại sau khi mất phản hồi", [fallback], (0, 1)),
                ("Gửi qua HTTP sự kiện MQTT đã ghi", [event], (0, 1)),
                ("Không xác nhận sự kiện thiếu mã", [{**event, "eventId": ""}], (0, 0)),
            ]:
                response = http.post(endpoint, json=batch, timeout=12)
                response.raise_for_status()
                receipt = response.json()
                actual = (receipt["processed"], receipt["duplicates"])
                check(label, "processed, duplicates", str(expected), str(actual), expected == actual)
        finally:
            subprocess.run(["docker", "start", BROKER], check=True, timeout=60)
            for _ in range(30):
                probe = subprocess.run(["docker", "exec", BROKER, "nc", "-z", "127.0.0.1", "1883"])
                if probe.returncode == 0:
                    break
                time.sleep(1)
        wait_for("Backend đăng ký lại sau khi broker khởi động", "mqtt_online và phiên thử",
                 state, "t|" + RUN + "-2",
                 lambda: publish("status", {"online": True, "fw": RUN + "-2"}))
        publish("events", event)
        publish("events", fallback)
        publish("events", {**event, "eventId": event_id + "-new"})
        wait_for("Nhận sự kiện mới sau khi gửi lặp", "Trạng thái đồng bộ",
                 f"select processed_status from locker_offline_events where event_id='{event_id}-new'", "PROCESSED")
        wait_for("Không nhân đôi sự kiện cũ", "Số dòng theo eventId", count, "1")
        wait_for("Không nhân đôi giữa HTTP và MQTT", "Số dòng theo eventId",
                 f"select count(*) from locker_offline_events where locker_id={locker} "
                 f"and event_id='{event_id}-http'", "1")
        for suffix in ("", "-http", "-new"):
            wait_for("Đối soát giao nhận " + (suffix or "MQTT"), "Số phiếu mở theo eventId",
                     f"select count(*) from locker_incidents where locker_id={locker} "
                     f"and status='OPEN' and note like '%eventId={event_id}{suffix}'", "1")
    finally:
        publish("status", {"online": False})
        wait_for("Đưa tủ QA về ngoại tuyến", "mqtt_online", f"select mqtt_online from lockers where id={locker}", "f")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        (ROOT / f"qa-mqtt-failed-{RUN}.log").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        raise
    (ROOT / "qa-mqtt.log").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
