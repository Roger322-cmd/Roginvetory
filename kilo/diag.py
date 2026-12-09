#!/usr/bin/env python3
import imaplib, smtplib, ssl, sys

U = "mtangerodger@gmail.com"
P = "hkeq svrm fjjo ptxs"

print("== imap plain")
for pw in (P, P.replace(" ", "")):
    try:
        m = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=25)
        print("login", repr(pw), m.login(U, pw))
        print("select", m.select("INBOX"))
        print("search", m.search(None, "ALL")[1][0][:100])
        m.logout()
    except Exception as e:
        print("ERR", repr(pw), type(e).__name__, e)

print("== smtp 587")
for pw in (P, P.replace(" ", "")):
    try:
        s = smtplib.SMTP("smtp.gmail.com", 587, timeout=25)
        s.starttls(context=ssl.create_default_context())
        print("smtp login", repr(pw), s.login(U, pw))
        s.quit()
    except Exception as e:
        print("SMTPERR", repr(pw), type(e).__name__, e)

print("== pop3")
try:
    import poplib
    for pw in (P,):
        p = poplib.POP3_SSL("pop.gmail.com", 995, timeout=25)
        print("pop", p.user(U), p.pass_(pw), p.stat())
        p.quit()
except Exception as e:
    print("POPERR", type(e).__name__, e)
