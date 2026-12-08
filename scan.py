#!/usr/bin/env python3
"""ghostlink scanner — probe a host, check the bait page, print the link."""
import sys, socket, ssl, urllib.request, argparse, json
from concurrent.futures import ThreadPoolExecutor

def probe(host, port, tls):
    scheme = "https" if tls else "http"
    url = f"{scheme}://{host}:{port}/"
    try:
        ctx = ssl._create_unverified_context() if tls else None
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6, context=ctx) as r:
            body = r.read(4000).decode("utf-8", "ignore")
            title = ""
            if "<title>" in body:
                title = body.split("<title>",1)[1].split("</title>",1)[0]
            return {"url": url, "code": r.status, "title": title, "ok": True}
    except Exception as e:
        return {"url": url, "err": str(e)[:80], "ok": False}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hosts", nargs="+", help="IP or host")
    ap.add_argument("--port", type=int, default=443)
    ap.add_argument("--http", action="store_true", help="probe plain HTTP")
    a = ap.parse_args()
    tls = not a.http
    with ThreadPoolExecutor(max_workers=8) as ex:
        for r in ex.map(lambda h: probe(h, a.port, tls), a.hosts):
            if r["ok"]:
                print(f"[+] {r['url']}  {r['code']}  {r['title'][:50]}")
            else:
                print(f"[-] {r['url']}  {r['err']}")

if __name__ == "__main__":
    main()
