#!/usr/bin/python3
# -*- coding: utf-8 -*-
import utils

def main():
    # briše sessid svim korisnicima (sigurnije)
    utils.clear_all_sessions()
    print("Status: 302 Found")
    print("Location: /cgi-bin/login.py")
    print("Set-Cookie: pysessid=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT")
    print("Content-Type: text/html; charset=utf-8")
    print()
    print('<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0; url=/cgi-bin/login.py"></head>')
    print('<body>Odjava uspešna. Vraćam na stranicu za prijavu…</body></html>')

if __name__ == "__main__":
    main()
