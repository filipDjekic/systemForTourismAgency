#!/usr/bin/python3
"""
Login script for the seminarski betting application.

Presents a login form on GET and processes credentials on POST.  On
successful authentication a random session id is generated, stored in
the database and returned to the client via a cookie.  Existing
sessions are recognised via the ``pysessid`` cookie and automatically
redirected to the home page.

The login form uses the common site stylesheet for a consistent look.
"""

import cgi
import os
from http import cookies
import html

import utils

utils.init_db()  # ensure database exists on first run


def parse_cookie() -> str:
    """Extract the pysessid cookie value from the HTTP_COOKIE string."""
    cookie_str = os.environ.get("HTTP_COOKIE", "")
    for part in cookie_str.split(";"):
        part = part.strip()
        if not part:
            continue
        if part.startswith("pysessid="):
            return part.split("=", 1)[1]
    return ""


def redirect_to_home(sessid: str):
    """Send a 302 redirect to the home page with an updated session id."""
    # Compose cookie header
    cookie = cookies.SimpleCookie()
    cookie["pysessid"] = sessid
    cookie["pysessid"]["path"] = "/"
    # Print HTTP headers for redirect
    print("Status: 302 Found")
    for morsel in cookie.values():
        print(morsel.output())
    print("Location: /cgi-bin/homepage.py")
    print()


def main():
    form = cgi.FieldStorage()
    # Check existing session
    current_sessid = parse_cookie()
    user = utils.get_user_by_sessid(current_sessid)
    if user:
        # Already logged in; redirect
        redirect_to_home(current_sessid)
        return
    # Determine request method
    method = os.environ.get("REQUEST_METHOD", "GET").upper()
    if method == "POST":
        username = form.getfirst("username", "").strip()
        password = form.getfirst("password", "")
        auth_user = utils.authenticate(username, password)
        if auth_user:
            new_sessid = utils.generate_sessid()
            utils.set_user_sessid(auth_user["id"], new_sessid)
            redirect_to_home(new_sessid)
            return
        else:
            message = "Invalid username or password."
    else:
        message = ""
    # Render login form
    print("Content-type: text/html\n")
    print("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Login</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <div class="container">
        <h2>Login</h2>
        {message_block}
        <form action="/cgi-bin/login.py" method="post">
            <div class="form-group">
                <label for="username">Username:</label>
                <input type="text" id="username" name="username" required>
            </div>
            <div class="form-group">
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            <div class="form-group">
                <input class="btn" type="submit" value="Login">
            </div>
        </form>
        <p>Don't have an account? <a href="/cgi-bin/registration.py">Register here</a>.</p>
    </div>
</body>
</html>
""".format(message_block=(f'<div class="message">{html.escape(message)}</div>' if message else "")))


if __name__ == "__main__":
    main()