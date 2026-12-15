"""Measure the unmodified desktop HTTP service on Linux, using synthetic PDFs only."""
import http.client
import json
import os
from pathlib import Path
import resource
import secrets
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlparse

import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "services/pdf-engine"
FIX = ROOT / "apps/web/e2e/fixtures"


def rss(pid: int) -> int:
    proc = Path("/proc") / str(pid)
    try:
        own = int((proc / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
        children = {int(child) for task in (proc / "task").iterdir()
                    for child in (task / "children").read_text().split()}
        return own + sum(map(rss, children))
    except (OSError, IndexError, ValueError):
        return 0


def request(url, token, endpoint, data=b"", **fields):
    headers = {"Authorization": "Bearer " + token}
    body = None
    if data:
        sep = secrets.token_hex(16)
        headers["Content-Type"] = "multipart/form-data; boundary=" + sep
        prefix = f'--{sep}\r\nContent-Disposition: form-data; name="'
        form = "".join(f'{prefix}{k}"\r\n\r\n{v}\r\n' for k, v in fields.items())
        form += prefix + 'file"; filename="qa.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        body = form.encode() + data + f"\r\n--{sep}--\r\n".encode()
    client = http.client.HTTPConnection(url.hostname, url.port, timeout=60)
    try:
        start = time.perf_counter()
        client.request("POST" if data else "GET", endpoint, body, headers)
        res = client.getresponse()
        out = res.read()
        elapsed = (time.perf_counter() - start) * 1000
        assert res.status == 200, (endpoint, res.status, out[:200])
        if endpoint.endswith("organize"):
            with pdf.open(stream=out, filetype="pdf") as doc:
                plan = json.loads(fields["plan"])
                assert len(doc) == len(plan["pages"]) and not doc.is_repaired
                if "redactions" in plan:
                    assert res.getheader("X-Pdf-Secure-Redaction") == "verified"
                    assert not doc[0].get_text() and len(doc[0].get_images()) == 1
                if "stamps" in plan:
                    assert "CONFIDENTIEL" in doc[0].get_text()
        return round(elapsed, 3)
    finally:
        client.close()


def run(path, warm):
    token = secrets.token_hex(32)
    cmd = [sys.executable, "-m", "app.desktop_server", "--port", "0"]
    for folder in ["temp", "log", "cache", "data"]:
        cmd.extend([f"--{folder}-dir", str(path / folder)])
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=ENGINE, stdout=subprocess.PIPE,
                            env=dict(os.environ, PDF_ENGINE_DESKTOP_TOKEN=token))
    try:
        line = proc.stdout.readline().decode()
        assert line.startswith("PDF_ENGINE_READY "), line
        url = urlparse(line.split()[1])
        request(url, token, "/health")
        cold = round((time.perf_counter() - start) * 1000, 3)
        if warm:
            print("initial_RSS_KiB", rss(proc.pid) // 1024)
            exercise(proc.pid, url, token)
        return cold
    finally:
        proc.terminate()
        assert proc.wait(timeout=10) == 0


def exercise(pid, url, token):
    small = (FIX / "pdf-small-1-page.pdf").read_bytes()
    large = (FIX / "pdf-multipage-250.pdf").read_bytes()
    with pdf.open() as doc:
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 110), "SECRET_TEST_12345")
        synthetic = doc.tobytes(no_new_id=True)
    print("bytes", len(small), len(large), len(synthetic))
    rect = dict(x0=30, y0=260, x1=210, y1=310)
    zone = dict(id="r", type="redaction", page=1, rect=rect)
    stamp = dict(id="w", type="stamp", purpose="watermark", layoutVersion=2,
                 groupId="g", page=1, rect=dict(x0=0, y0=0, x1=400, y1=400),
                 text="CONFIDENTIEL", fontFamily="Helvetica", fontSizeMode="fit",
                 fontSize=72, color="#b91c1c", rotation=-45, opacity=0.25,
                 watermarkScale=0.9, paddingRatio=0.04, border=False, fillOpacity=0)
    cases = [("health", "/health", b"", {}),
             ("spans", "/pdf/native-text", synthetic, {"pageIndex": 0})]
    for label, src, count, opts in [
        ("export1", small, 1, {}), ("export250", large, 250, {}),
        ("watermark", synthetic, 1, dict(stamps=[stamp])),
        ("redaction", synthetic, 1, dict(redactions=[zone])),
    ]:
        plan = dict(schemaVersion=2, pages=[dict(sourcePageIndex=i) for i in range(count)], **opts)
        cases.append((label, "/pdf/export/organize", src, {"plan": json.dumps(plan)}))
    cases.append(("txt", "/convert", (FIX / "conversion-simple-text.pdf").read_bytes(),
                  dict(target_format="txt", ocr_mode="never")))
    for name, endpoint, data, fields in cases:
        stop = threading.Event()
        samples = []

        def observe():
            while not stop.wait(0.01):
                samples.append(rss(pid))

        thread = threading.Thread(target=observe)
        thread.start()
        try:
            values = [request(url, token, endpoint, data, **fields) for _ in range(22)]
        finally:
            stop.set()
            thread.join()
        time.sleep(0.1)
        report(name, values[2:])
        print("peak/end_KiB", max(samples, default=0) // 1024, rss(pid) // 1024)


def report(name, values):
    print(name, "median/p95_ms", statistics.median(values), sorted(values)[-2 if len(values) == 20 else -1], values)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT / "data/output") as folder:
        report("startup", [run(Path(folder) / str(i), i == 6) for i in range(7)])
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    print("children_user/system_s", usage.ru_utime, usage.ru_stime)
