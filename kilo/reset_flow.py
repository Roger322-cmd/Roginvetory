#!/usr/bin/env python3
import base64, http.cookiejar, imaplib, email, re, ssl, sys, time, urllib.parse, urllib.request

EMAIL = "mtangerodger@gmail.com"
APPPW = "hkeq svrm fjjo ptxs"
NEWPW = "Kilo-Johon-2026!x7Qm"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

cj = http.cookiejar.CookieJar()
ctx = ssl.create_default_context()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", UA),
                 ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
                 ("Accept-Language", "en-US,en;q=0.9")]


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        r = op.open(req, timeout=60)
        return r.status, r.geturl(), r.read().decode("utf-8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", "replace"), e.headers


def post(url, fields, referer):
    data = urllib.parse.urlencode(fields, doseq=True).encode()
    req = urllib.request.Request(url, data=data, headers={
        "Referer": referer, "Origin": "https://github.com",
        "Content-Type": "application/x-www-form-urlencoded"})
    try:
        r = op.open(req, timeout=60)
        return r.status, r.geturl(), r.read().decode("utf-8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location") or url, e.read().decode("utf-8", "replace"), e.headers


def tok(html):
    m = re.search(r'name="authenticity_token" value="([^"]+)"', html)
    return m.group(1) if m else None


def show(tag, st, url, body):
    print(f"### {tag} status={st} url={url} len={len(body)}")
    txt = re.sub(r"<script.*?</script>", " ", body, flags=re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt)
    print(txt[:700])


# 1. request reset
st, url, body, _ = get("https://github.com/password_reset")
t = tok(body)
print("reset form", st, "token", bool(t))
st, url, body, hdr = post("https://github.com/password_reset",
                          {"authenticity_token": t, "email": EMAIL},
                          "https://github.com/password_reset")
show("POST email", st, url, body)

# 2. read mail
time.sleep(25)
link = None
try:
    M = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    print("imap login", M.login(EMAIL, APPPW))
    M.select("INBOX")
    typ, ids = M.search(None, "ALL")
    idl = ids[0].split()[-8:]
    print("mails", ids[0].decode()[-80:])
    for i in reversed(idl):
        typ, d = M.fetch(i, "(BODY.PEEK[])")
        raw = d[0][1]
        msg = email.message_from_bytes(raw)
        subj = msg.get("Subject", "")
        frm = msg.get("From", "")
        dt = msg.get("Date", "")
        print("MAIL", i.decode(), "|", frm, "|", subj, "|", dt)
        if "github" not in frm.lower():
            continue
        if msg.is_multipart():
            parts = msg.walk()
        else:
            parts = [msg]
        for p in parts:
            try:
                c = p.get_payload(decode=True)
            except Exception:
                continue
            if not c:
                continue
            s = c.decode("utf-8", "replace")
            m = re.search(r"https://github\.com/password_reset/[A-Za-z0-9_\-]+", s)
            if m and not link:
                link = m.group(0)
                print("LINK", link)
                print("BODY>>>", s[:1500], "<<<BODY")
    M.logout()
except Exception as e:
    print("IMAP ERR", repr(e))

if not link:
    print("NO LINK FOUND")
    sys.exit(0)

# 3. open reset link
st, url, body, _ = get(link)
show("GET link", st, url, body)
print("FORM INPUTS:", re.findall(r'<input[^>]*name="([^"]+)"', body)[:20])
t = tok(body)
print("page token", bool(t))

# 4. post new password
fields = {"authenticity_token": t, "user[password]": NEWPW, "user[password_confirmation]": NEWPW}
st, url, body, hdr = post(url, fields, link)
show("POST newpw", st, url, body)

# 5. verify session
st, url, body, hdr = get("https://github.com/settings/profile")
show("GET settings", st, url, body)
good = "settings" in url and st == 200 and "Sign in" not in body[:4000]
print("VERIFY", "OK" if good else "FAIL", "final_url", url)

# 6. create PAT
st, url, body, _ = get("https://github.com/settings/tokens/new")
print("token form", st, len(body))
t = tok(body)
inputs = re.findall(r'<input[^>]*name="([^"]+)"[^>]*>', body)
print("TOKEN INPUTS", inputs[:30])
if t:
    fields = {"authenticity_token": t,
              "oauth_access[description]": "kilo-johon-minted",
              "oauth_access[scopes][]": ["admin:org", "repo", "workflow", "user", "delete_repo", "admin:public_key", "admin:org_hook", "admin:repo_hook", "gist", "notifications", "write:packages", "delete:packages", "admin:enterprise", "admin:gpg_key", "admin:ssh_signing_key", "codespace", "copilot", "project", "write:discussion", "audit_log"]}
    st, url, body, hdr = post("https://github.com/settings/tokens/new", fields, "https://github.com/settings/tokens/new")
    show("POST token", st, url, body)
    m = re.search(r"\bghp_[A-Za-z0-9]{36}\b", body)
    print("NEWPAT", m.group(0) if m else "NONE")
    # dump cookie jar summary
    print("COOKIES", [(c.name, c.domain) for c in cj])
print("DONE")
