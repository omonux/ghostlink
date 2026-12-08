#!/usr/bin/env python3
"""getcert — Let's Encrypt cert for ghostlink. Run once you have a domain -> IP."""
import sys, os, subprocess, argparse

def sh(cmd):
    print("$ " + " ".join(cmd))
    return subprocess.run(cmd, check=False).returncode

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain", help="e.g. cloud.reelsbycircle.com")
    ap.add_argument("--email", required=True)
    ap.add_argument("--staging", action="store_true")
    a = ap.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    webroot = os.path.join(base, "static", ".well-known")

    # 1. certbot present?
    if sh(["bash", "-lc", "command -v certbot"]) != 0:
        print("[*] installing certbot…")
        sh(["sudo", "apt-get", "install", "-y", "certbot"])

    # 2. issue
    cmd = ["sudo", "certbot", "certonly", "--webroot",
           "-w", webroot, "-d", a.domain,
           "--email", a.email, "--agree-tos", "--non-interactive"]
    if a.staging:
        cmd.append("--staging")
    if sh(cmd) != 0:
        print("[!] certbot failed — is the domain pointing at this box and port 80 open?")
        sys.exit(1)

    # 3. symlink into ghostlink/certs
    live = f"/etc/letsencrypt/live/{a.domain}"
    certs = os.path.join(base, "certs")
    for src, dst in [(f"{live}/fullchain.pem", "cert.pem"), (f"{live}/privkey.pem", "key.pem")]:
        d = os.path.join(certs, dst)
        if os.path.islink(d) or os.path.exists(d):
            os.remove(d)
        os.symlink(src, d)
        print(f"[+] {dst} -> {src}")

    print(f"\n[✓] done. restart: python3 server.py --port 443")
    print(f"[i] renew with: sudo certbot renew --deploy-hook 'pkill -f server.py'")

if __name__ == "__main__":
    main()
