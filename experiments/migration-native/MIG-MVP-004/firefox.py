"""QA only. Start a dedicated Firefox --marionette profile on the local vector witness."""

import socket
import json
import base64
import sys
import time
from pathlib import Path

s = socket.create_connection(("127.0.0.1", 2828))
s.settimeout(15)


def read():
    b = b""
    while (c := s.recv(1)) != b":":
        if not c:
            raise EOFError()
        b += c
    n = int(b)
    b = b""
    while len(b) < n:
        chunk = s.recv(n - len(b))
        if not chunk:
            raise EOFError()
        b += chunk
    return json.loads(b)


print(read())


def send(k, **kw):
    d = json.dumps([0, 1, k, kw]).encode()
    s.sendall(str(len(d)).encode() + b":" + d)
    _, _, e, r = read()
    if e:
        raise ValueError(e)
    return r


def js(script):
    return send("WebDriver:ExecuteScript", script=script, args=[], newSandbox=True)[
        "value"
    ]


print(
    send("WebDriver:NewSession", capabilities={"alwaysMatch": {}})["capabilities"][
        "browserVersion"
    ]
)
print(
    js(
        'return [location.href,document.title,document.querySelector("canvas")?.width,devicePixelRatio,document.querySelector("#scaleSelect")?.value]'
    )
)
assert (
    js("return location.href")
    == "http://127.0.0.1:5173/e2e/fixtures/pdf-render-sharpness.pdf"
)
assert js("return typeof window.PDFViewerApplication") == "object"
for z in [25, 50, 75, 100, 150, 200]:
    js(f"window.PDFViewerApplication.pdfViewer.currentScale={z*0.0075}")
    time.sleep(1)
    print(
        z,
        js(
            'let c=document.querySelector(".page canvas");return [c.width,c.height,c.getBoundingClientRect().width,devicePixelRatio]'
        ),
    )
    assert js(
        'let c=document.querySelector(".page canvas");return [c.width,c.height,devicePixelRatio]'
    ) == [6 * z, 8 * z, 1]
    (Path(sys.argv[1]) / f"ff-{z}.png").write_bytes(
        base64.b64decode(
            js(
                'return document.querySelector(".page canvas").toDataURL().split(",")[1]'
            )
        )
    )
send("WebDriver:DeleteSession")
