#!/usr/bin/env python3
import imaplib, email, re, subprocess, sys, time, urllib.parse

UA = open("ua.txt").read().strip()
EMAIL = "mtangerodger@gmail.com"
APPPW = "hkeq svrm fjjo ptxs"
NEWPW = "Kilo-Johon-2026!x7Qm"
JAR = "jar.txt"


def curl(url, data=None, referer=None, out="out.html"):
    cmd = ["curl", "-sS", "-A", UA,
           "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
           "-H", "Accept-Language: en-US,en;q=0.9",
           "-c", JAR, "-b", JAR, "--max-time", "60",
           "-o", out, "-w", "%{http_code} %{redirect_url}", url]
    if data is not None:
        cmd += ["-H", "Origin: https://github.com", "-H", "Content-Type: application/x-www-form-urlencoded"]
        if referer:
            cmd += ["-H", "Referer: " + referer]
        for k, v in data:
            cmd += ["--data-urlencode", f"{k}={v}"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    body = open(out, "rb").read().decode("utf-8", "replace") if out else ""
    return p.stdout.strip(), body


def token(html):
    m = re.search(r'name="authenticity_token" value="([^"]+)"', html)
    return m.group(1) if m else None


def show(tag, res, body):
    print(f"### {tag} {res} len={len(body)}")
    t = re.sub(r"<script.*?</script>", " ", body, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    print(re.sub(r"\s+", " ", t)[:600])


body = open("body.html", encoding="utf-8", errors="replace").read()
t = token(body)
print("form token", bool(t))
res, body = curl("https://github.com/password_reset",
                 data=[("authenticity_token", t), ("email", EMAIL)],
                 referer="https://github.com/password_reset")
show("POST email", res, body)

# poll mail
link = None
for rnd in range(10):
    time.sleep(18)
    try:
        M = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=30)
        M.login(EMAIL, APPPW)
        M.select("INBOX")
        typ, ids = M.search(None, 'FROM "github"')
        idl = ids[0].split()[-5:]
        print("round", rnd, "github msgs", len(ids[0].split()))
        for i in reversed(idl):
            typ, d = M.fetch(i, "(BODY.PEEK[])")
            msg = email.message_from_bytes(d[0][1])
            subj = msg.get("Subject", "")
            print("MAIL", i.decode(), "|", subj)
            for p in (msg.walk() if msg.is_multipart() else [msg]):
                c = p.get_payload(decode=True)
                if not c:
                    continue
                s = c.decode("utf-8", "replace")
                m = re.search(r"https://github\.com/password_reset/[A-Za-z0-9_\-]+", s)
                if m and not link:
                    link = m.group(0)
                    print("LINK", link)
        M.logout()
    except Exception as e:
        print("IMAP ERR", repr(e))
    if link:
        break

if not link:
    print("NO LINK")
    sys.exit(0)

res, body = curl(link)
show("GET link", res, body)
print("inputs", re.findall(r'<input[^>]*name="([^"]+)"', body)[:20])
t = token(body)

fields = [("authenticity_token", t or "")]
for n in re.findall(r'<input[^>]*name="(user\[[^"]+)"', body):
    if "password" in n:
        fields.append((n, NEWPW))
res, body = curl(link, data=fields, referer=link)
show("POST newpw", res, body)

res, body = curl("https://github.com/settings/profile")
show("GET settings", res, body)
print("VERIFY", "OK" if "settings/profile" in res or ("Sign in" not in body[:5000] and "profile" in body.lower()) else "CHECK")

res, body = curl("https://github.com/settings/tokens/new")
print("tokenform", res, len(body), "token", bool(token(body)))
print("inputs", re.findall(r'<input[^>]*name="([^"]+)"', body)[:40])
t = token(body)
if t:
    scopes = ["repo", "workflow", "admin:org", "user", "delete_repo", "admin:public_key",
              "admin:org_hook", "admin:repo_hook", "admin:gpg_key", "admin:ssh_signing_key",
              "gist", "notifications", "write:packages", "delete:packages", "project",
              "write:discussion", "codespell", "audit_log"]
    fields = [("authenticity_token", t), ("oauth_access[description]", "kilo-johon-minted")]
    for s in scopes:
        fields.append(("oauth_access[scopes][]", s))
    res, body = curl("https://github.com/settings/tokens/new", data=fields,
                     referer="https://github.com/settings/tokens/new")
    show("POST token", res, body)
    m = re.search(r"\bghp_[A-Za-z0-9]{36}\b", body)
    print("NEWPAT", m.group(0) if m else "NONE")
print("DONE")
