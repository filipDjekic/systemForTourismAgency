#!/usr/bin/python3
"""
User registration script for the seminarski application.

Displays a registration form and processes submissions.  On a
successful registration the user is redirected to the login page.  All
fields are validated and appropriate error messages are shown on
failure.  A consistent look and feel is provided via the shared
stylesheet.
"""

import cgi
import os
from http import cookies
import html

import utils

utils.init_db()


def parse_cookie() -> str:
    cookie_str = os.environ.get("HTTP_COOKIE", "")
    for part in cookie_str.split(";"):
        part = part.strip()
        if part.startswith("pysessid="):
            return part.split("=", 1)[1]
    return ""


def redirect_to_home(sessid: str):
    # Compose cookie header
    cookie = cookies.SimpleCookie()
    cookie["pysessid"] = sessid
    cookie["pysessid"]["path"] = "/"
    print("Status: 302 Found")
    for morsel in cookie.values():
        print(morsel.output())
    print("Location: /cgi-bin/homepage.py")
    print()


def main():
    # Auto redirect if already logged in
    sessid = parse_cookie()
    user = utils.get_user_by_sessid(sessid)
    if user:
        redirect_to_home(sessid)
        return
    form = cgi.FieldStorage()
    method = os.environ.get("REQUEST_METHOD", "GET").upper()
    message = ""
    if method == "POST":
        username = form.getfirst("username", "").strip()
        email = form.getfirst("email", "").strip()
        password = form.getfirst("password", "")
        confirm = form.getfirst("confirm", "")
        # basic validation on password match
        if password != confirm:
            message = "Passwords do not match."
        else:
            err = utils.register_user(username, email, password)
            if not err:
                # Successful registration: show an alert and then redirect to login
                print("Content-type: text/html\n")
                print(f"<script>alert('Registration successful!'); window.location.href = '/cgi-bin/login.py';</script>")
                return
            else:
                # Registration failed: show alert with reason and re-render form
                # We set message so that it can be displayed in the form as well
                message = err
    # Show form
    print("Content-type: text/html\n")
    # Prepare alert script if there is an error message
    alert_script = ""
    if message:
        # Escape single quotes in the message for JavaScript
        esc_msg = html.escape(message).replace("'", "\\'")
        alert_script = f"<script>alert('{esc_msg}');</script>"
    print(f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Register</title>
        <link rel="stylesheet" href="/static/css/style.css">
    </head>
    <body>
        <div class="container">
            <h2>Register</h2>
            {alert_script}
            <form action="/cgi-bin/registration.py" method="post">
                <div class="form-group">
                    <label for="username">Username:</label>
                    <input type="text" id="username" name="username" required>
                </div>
                <div class="form-group">
                    <label for="email">Email:</label>
                    <input type="email" id="email" name="email" required>
                </div>
                <div class="form-group">
                    <label for="password">Password:</label>
                    <input type="password" id="password" name="password" required>
                </div>
                <div class="form-group">
                    <label for="confirm">Confirm Password:</label>
                    <input type="password" id="confirm" name="confirm" required>
                </div>
                <div class="form-group">
                    <input class="btn" type="submit" value="Register">
                </div>
            </form>
            <p>Already have an account? <a href="/cgi-bin/login.py">Login here</a>.</p>
        </div>
    </body>
    </html>
    """.format(alert_script=alert_script))


if __name__ == "__main__":
    main()