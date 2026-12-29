"""Run Maven Verify against disposable Postgres and the QA OCR health route only."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import time
from urllib.request import build_opener, ProxyHandler


ROOT = Path(__file__).resolve().parent


@contextmanager
def temporary_container(*args, env=None):
    container = subprocess.check_output(["docker", "run", "--rm", "-d", *args],
                                        text=True, env=env).strip()
    if not re.fullmatch("[0-9a-f]{64}", container):
        raise RuntimeError("Docker did not return a container ID")
    try:
        yield container
    finally:
        subprocess.run(["docker", "stop", container], check=True, stdout=subprocess.DEVNULL)


def verify():
    mvn = shutil.which("mvn")
    if not mvn:
        raise RuntimeError("Maven is required")
    project = subprocess.check_output(["docker", "inspect", "--format",
        '{{index .Config.Labels "com.docker.compose.project"}}', "campushub-qa-ocr"], text=True).strip()
    if project != "campushub-qa":
        raise RuntimeError("Expected QA OCR container")
    config = ROOT / "qa-ocr-health.conf"
    secret = secrets.token_hex(24)
    with temporary_container("--network", "campushub-qa_external", "--network", "campushub-qa_internal",
                             "-p", "127.0.0.1:8081:80", "--mount",
                             f"type=bind,source={config},target=/etc/nginx/conf.d/default.conf,readonly",
                             "nginx:1.27-alpine"), temporary_container(
            "-p", "127.0.0.1::5432", "-e", "POSTGRES_USER=qa_test", "-e", "POSTGRES_DB=campushub_test",
            "-e", "POSTGRES_PASSWORD", "postgres:16-alpine", env=dict(os.environ, POSTGRES_PASSWORD=secret)) as db:
        address = subprocess.check_output(["docker", "port", db, "5432/tcp"], text=True).strip()
        if not re.fullmatch(r"127\.0\.0\.1:[0-9]+", address):
            raise RuntimeError("Expected loopback Postgres")
        for _ in range(30):
            if subprocess.run(["docker", "exec", db, "pg_isready", "-U", "qa_test", "-d",
                               "campushub_test", "-h", "127.0.0.1"], stdout=subprocess.DEVNULL).returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("Test database unavailable")
        with build_opener(ProxyHandler({})).open("http://127.0.0.1:8081/api/v1/health", timeout=5) as response:
            if json.load(response).get("status") != "ok":
                raise RuntimeError("OCR not ready")
        env = dict(os.environ, CAMPUSHUB_TEST_DB_USER="qa_test", CAMPUSHUB_TEST_DB_PASSWORD=secret,
                   CAMPUSHUB_TEST_DB_URL=f"jdbc:postgresql://{address}/campushub_test")
        with (ROOT / "qa-verify.log").open("w", encoding="utf8") as output:
            subprocess.run([mvn, "-o", "-Ppostgres-integration", "verify", "-B"],
                           cwd=ROOT.parent / "CampusHub-Backend", env=env, check=True,
                           stdout=output, stderr=subprocess.STDOUT)
    for line in (ROOT / "qa-verify.log").read_text(encoding="utf8", errors="replace").splitlines():
        if "Tests run:" in line and " -- in " not in line or "BUILD SUCCESS" in line:
            print(line)


if __name__ == "__main__":
    verify()
