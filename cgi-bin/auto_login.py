import os
from http import cookies
import utils

def _get_sessid_from_cookie() -> str:
    cookie_str = os.environ.get("HTTP_COOKIE", "")
    for part in cookie_str.split(";"):
        part = part.strip()
        if part.startswith("pysessid="):
            return part.split("=", 1)[1]
    return ""

def _redirect(location: str, ck: cookies.SimpleCookie | None = None):
    print("Status: 302 Found")
    if ck is not None:
        # emit Set-Cookie header(s)
        for morsel in ck.values():
            print(morsel.output())
    print(f"Location: {location}")
    print()  # blank line ends headers

def main():
    # make sure DB exists
    utils.init_db()

    sessid = _get_sessid_from_cookie()
    user = utils.get_user_by_sessid(sessid)

    if user:
        # refresh cookie and go to homepage
        ck = cookies.SimpleCookie()
        ck["pysessid"] = sessid
        ck["pysessid"]["path"] = "/"
        _redirect("/cgi-bin/homepage.py", ck)
    else:
        # not logged in -> to login
        _redirect("/cgi-bin/login.py")

if __name__ == "__main__":
    main()
