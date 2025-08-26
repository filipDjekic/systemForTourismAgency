#!/usr/bin/python3
"""
Homepage / dashboard for logged in users.

Displays a navigation bar with the current user's username, links to
their profile and a logout action, and a grid of available games.  Each
game is represented by a card with a title, an image, and a play
button.  Access to this page requires a valid session; unauthenticated
visitors are redirected to the login page.
"""

import os
from http import cookies
import utils


def parse_cookie() -> str:
    cookie_str = os.environ.get("HTTP_COOKIE", "")
    for part in cookie_str.split(";"):
        part = part.strip()
        if part.startswith("pysessid="):
            return part.split("=", 1)[1]
    return ""


def redirect_to_login():
    print("Status: 302 Found")
    print("Location: /cgi-bin/login.py")
    print()


def main():
    sessid = parse_cookie()
    user = utils.get_user_by_sessid(sessid)
    if not user:
        redirect_to_login()
        return
    # Define available games
    games = [
        {
            "slug": "lucky_six",
            "title": "Lucky Six",
            "image": "/static/images/lucky_six.png",
            "script": "/cgi-bin/lucky_six.py",
            "description": "Guess six numbers and watch as the balls are drawn!"
        },
        {
            "slug": "horse_race",
            "title": "Horse Race",
            "image": "/static/images/horse_race.png",
            "script": "/cgi-bin/horse_race.py",
            "description": "Bet on your favourite pixel pony and cheer it on to victory."
        },
        {
            "slug": "dog_race",
            "title": "Dog Race",
            "image": "/static/images/dog_race.png",
            "script": "/cgi-bin/dog_race.py",
            "description": "Pick a pup and watch the hounds dash for the finish."
        },
        {
            "slug": "book_of_ra",
            "title": "Book of Ra Slot",
            "image": "/static/images/book_of_ra.png",
            "script": "/cgi-bin/book_of_ra.py",
            "description": "Spin the reels of an ancient Egyptian adventure."
        },
        {
            "slug": "fruit_slot",
            "title": "Fruit Slot",
            "image": "/static/images/fruit_slot.png",
            "script": "/cgi-bin/fruit_slot.py",
            "description": "Classic slot machine fun with juicy fruits."
        },
        {
            "slug": "blackjack",
            "title": "Blackjack",
            "image": "/static/images/blackjack.png",
            "script": "/cgi-bin/blackjack.py",
            "description": "Try your luck against the dealer in this casino classic."
        },
    ]
    print("Content-type: text/html\n")
    print("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Dashboard</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <div class="navbar">
        <div>Welcome, {username}</div>
        <div class="nav-links">
            <a href="/cgi-bin/profile.py">My Profile</a>
            <a href="/cgi-bin/logout.py">Logout</a>
        </div>
    </div>
    <div class="container">
        <h2>Available Games</h2>
        <div class="card-grid">
""".format(username=user["username"]))
    # Print cards
    for game in games:
        print("""
            <div class="card">
                <img src="{image}" alt="{title}">
                <h3>{title}</h3>
                <p>{description}</p>
                <a href="{script}"><button class="btn">Play</button></a>
            </div>
        """.format(**game))
    print("""
        </div>
    </div>
</body>
</html>
""")


if __name__ == "__main__":
    main()