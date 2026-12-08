#!/usr/bin/env python3
"""detect_test — audit the bait page for the signals that get links flagged.
Keyless: SafeBrowsing, TLS, headers, redirects, external deps, cert trust."""
import sys, ssl, socket, json, urllib.request, urllib.parse, argparse, re

UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36"

def sb(url):
    enc = urllib.parse.quote(url, safe="")
    try:
        req = urllib.request.Request(
            f"https://transparencyreport.google.com/transparencyreport/api/v3/safebrowsing/status?site={enc}",
            headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode("utf-8", "ignore")
        m = re.search(r'\[\["sb\.ssr",(\d+)', body)
        code = int(m.group(1)) if m else -1
        return {0:"SAFE",1:"UNKNOWN",2:"DANGEROUS",3:"UNKNOWN",4:"UNKNOWN",5:"UNKNOWN",6:"NOT_LISTED"}.get(code, f"code{code}")
    except Exception as e:
        msg = str(e)[:40]
        return "RATE_LIMIT" if "429" in msg else f"err:{msg}"

def tls(host, port=443):
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=10) as s:
            with ctx.wrap_socket(s, server_hostname=host) as ss:
                c = ss.getpeercert()
                iss = dict(x[0] for x in c["issuer"]).get("organizationName", "?")
                return f"TRUSTED ({iss})"
    except ssl.SSLCertVerificationError as e:
        return f"UNTRUSTED ({e.verify_message[:40]})"
    except Exception as e:
        return f"err:{str(e)[:40]}"

def headers(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            h = r.headers
            return {"status": r.status, "server": h.get("Server","-"),
                    "redirects": len(r.geturl()) and (r.geturl() != url)}
    except Exception as e:
        return {"err": str(e)[:50]}

def external(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8","ignore")
        ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
        return ext[:5]
    except Exception:
        return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    a = ap.parse_args()
    u = a.url; p = urllib.parse.urlparse(u); host = p.hostname; port = p.port or 443
    print(f"[*] {u}\n")
    results = {}
    results["SafeBrowsing"] = sb(u)
    results["TLS"] = tls(host, port)
    h = headers(u)
    results["HTTP"] = f"{h.get('status','?')} server={h.get('server','-')}"
    results["redirect"] = "yes" if h.get("redirects") else "no"
    ext = external(u)
    results["external_deps"] = f"{len(ext)} {ext}" if ext else "0 (all self-hosted)"
    for k,v in results.items():
        print(f"  {k:16} {v}")
    print()
    flags = []
    if results["SafeBrowsing"] not in ("SAFE","NOT_LISTED","RATE_LIMIT"): flags.append("SafeBrowsing")
    if "UNTRUSTED" in results["TLS"]: flags.append("cert")
    if results["redirect"] == "yes": flags.append("redirect")
    if ext: flags.append("external-deps")
    print("VERDICT:", "CLEAN ✓" if not flags else "FLAGS: " + ", ".join(flags))

if __name__ == "__main__":
    main()
