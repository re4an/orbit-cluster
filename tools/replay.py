"""Capture the actual demo and package a read-only, offline interactive replay."""

import argparse
import base64
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "orbit" / "web"


def capture():
    opener = build_opener(ProxyHandler({}))
    url = "http://127.0.0.1:9416/api/"

    def request(path, data=None):
        req = Request(
            url + path,
            json.dumps(data).encode() if data else None,
            headers={"Content-Type": "application/json", "X-Orbit": "console"},
        )
        with opener.open(req, timeout=30) as res:
            return res.read()

    server = subprocess.Popen([sys.executable, str(ROOT / "run.py"), "demo", "--no-browser"])
    try:
        frames = []
        start = time.monotonic()
        for second in range(240):
            time.sleep(max(0, start + second + 1 - time.monotonic()))
            if server.poll() is not None:
                raise RuntimeError("Demo could not start. Check ports 9416 and 9417.")
            if second < 18:
                continue
            if second in (26, 35):
                request("local", dict(name="node-07", action="stop" if second == 26 else "start"))
            data = json.loads(request("state"))
            frames.append(data)
            if second % 10 == 0:
                print(second, [(j["kind"], j["done"]) for j in data["jobs"]], flush=True)
            if len(data["jobs"]) == 3 and all(j["state"] == "completed" for j in data["jobs"]):
                break
        else:
            raise RuntimeError("Demo exceeded four minutes")
        if not any(j["retries"] for j in data["jobs"]):
            raise RuntimeError("Missed the failure. Capture another run.")
        reports = [json.loads(request(f"jobs/{j['id']}/report.json")) for j in data["jobs"]]
        render = next(j["id"] for j in data["jobs"] if j["kind"] == "render")
        gif = request(f"jobs/{render}/preview.gif")
        return dict(states=frames, preview=base64.b64encode(gif).decode(), reports=reports)
    finally:
        server.terminate()
        server.wait(timeout=20)


def build(recording, output):
    def asset(name, mime):
        return "data:" + mime + ";base64," + base64.b64encode((WEB / name).read_bytes()).decode()

    css = (WEB / "style.css").read_text(encoding="utf8")
    css = re.sub(
        r'url\(["\x27]?(fonts/[^)\x27"]+\.woff)["\x27]?\)',
        lambda m: "url(" + asset(m[1], "font/woff") + ")",
        css,
    )
    html = (WEB / "index.html").read_text(encoding="utf8")
    html = html.replace("mark.svg", asset("mark.svg", "image/svg+xml"))
    html = re.sub(
        r'<link rel="stylesheet" href="style.css"\s*/?>',
        lambda _: "<style>" + css + "</style>",
        html,
    )
    font_license = (WEB / "fonts" / "OFL.txt").read_text(encoding="utf8")
    html = html.replace("</head>", "<!-- Inter font license\n" + font_license + " -->\n</head>")
    states = json.dumps(recording["states"], separators=(",", ":")).replace("<", "\\u003c")
    prelude = (
        "window.orbitRecording="
        + states
        + ';window.previewImage="data:image/gif;base64,'
        + recording["preview"]
        + '";'
    )
    for script in ["map.js", "app.js"]:
        src = (WEB / script).read_text(encoding="utf8")
        html = html.replace(
            f'<script src="{script}"></script>', "<script>" + prelude + "\n" + src + "</script>"
        )
        prelude = ""
    Path(output).write_text(html, encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, help="Existing JSON capture to repackage")
    p.add_argument("--save", type=Path, help="Keep a raw capture as JSON")
    p.add_argument("--output", default="Orbit-Replay.html")
    args = p.parse_args()
    data = json.loads(args.source.read_bytes()) if args.source else capture()
    if args.save:
        args.save.write_text(json.dumps(data), encoding="utf8")
    build(data, args.output)
