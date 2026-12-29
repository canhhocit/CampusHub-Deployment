"""Local browser-only QR preview. Synthetic values, no KYC submission or real images."""
import base64
import json
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from check_qa import BASE

ROOT = Path(__file__).resolve().parent
WIDTHS = (375, 768, 1024, 1440)
MODES = ("worker", "blocked", "load-error", "replace", "invalid")


def pictures(browser):
    js = """
    const {QRCodeSVG} = require('qrcode.react');
    const values = ['000000000000||QA SAMPLE|01012000|X|TEST|02022022','sample|other|not an ID'];
    console.log(JSON.stringify(values.map(value => require('react-dom/server').renderToStaticMarkup(
      require('react').createElement(QRCodeSVG,{value,size:350,marginSize:4})))));
    """
    svgs = json.loads(subprocess.check_output(["node", "-e", js], cwd=ROOT.parent / "CampusHub-Frontend"))
    page = browser.new_page()
    try:
        return [base64.b64decode(page.evaluate("""async svg => {
          const img = new Image();
          img.src='data:image/svg+xml,'+encodeURIComponent(svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" '));
          await img.decode();
          const canvas = document.createElement('canvas');
          canvas.width=350; canvas.height=350;
          canvas.getContext('2d').drawImage(img,0,0);
          return canvas.toDataURL().split(',')[1];
        }""", svg)) for svg in svgs]
    finally:
        page.close()


def scenario(browser, width, mode, images):
    page = browser.new_page(viewport={"width": width, "height": 850}, service_workers="block")
    page.set_default_timeout(9000)
    errors, submissions = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:70]))

    def route(r):
        if not r.request.url.startswith(BASE + "/"):
            return r.abort()
        path = urlsplit(r.request.url).path
        if not path.startswith("/api/"):
            if mode == "load-error" and "/qr.worker-" in path:
                return r.abort()
            return r.continue_()
        if r.request.method == "POST" and "/identity/" in path:
            submissions.append(path)
        if path.endswith("/auth/me"):
            return r.fulfill(json=dict(username="fixture",fullName="QA",identityVerified=False,
                                      identityReviewStatus="NOT_SUBMITTED", authorities=[dict(authority="ROLE_USER")]))
        if path.endswith("/attempts/me"):
            return r.fulfill(status=204)
        return r.fulfill(json=[])

    page.route("**/*", route)
    page.add_init_script("""
        localStorage.setItem('campushub_access_token','fixture');
        delete window.BarcodeDetector;
        const Native = window.Worker;
        window.created = window.closedWorkers = 0;
        window.Worker = class extends Native {
          constructor(url, opts) {
            if (MODE === 'blocked') throw new DOMException('Blocked','SecurityError');
            super(url,opts);
            window.created++;
          }
          postMessage(...args) {
            if (MODE === 'replace' && window.created === 1) return;
            return super.postMessage(...args);
          }
          terminate(){window.closedWorkers++;super.terminate()}
        };
    """.replace("MODE",json.dumps(mode)))
    try:
        page.goto(BASE + "/verify-identity")
        upload = page.locator('input[type=file]').first
        def choose(index):
            upload.set_input_files(dict(name=f"fixture-{index}.png",mimeType="image/png",buffer=images[index]))
        if mode == "replace":
            choose(1)
            page.wait_for_function("window.created===1")
        choose(1 if mode == "invalid" else 0)
        if mode == "invalid":
            page.get_by_text("Mã QR không đúng định dạng CCCD", exact=False).wait_for()
            assert not page.get_by_text("Đã nhận diện mã QR trên CCCD").count()
        else:
            page.get_by_text("000000000000",exact=True).wait_for()
            page.get_by_text("01/01/2000",exact=True).wait_for()
        counts = page.evaluate("[window.created,window.closedWorkers]")
        expected = 0 if mode=="blocked" else 2 if mode=="replace" else 1
        assert counts == [expected,expected], counts
        assert not errors and not submissions, (errors, submissions)
        print("PASS", mode, width, flush=True)
    finally:
        page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        images = pictures(browser)
        for width in WIDTHS:
            for mode in MODES:
                scenario(browser,width,mode,images)
        browser.close()
