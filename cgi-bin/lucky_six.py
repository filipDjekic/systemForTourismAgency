#!/usr/bin/python3
"""
Lucky Six game script.


Players choose six distinct numbers between 1 and 48 and wager a stake.
The game draws a total of **twenty** numbers without replacement (as in the
real Lucky Six).  Winnings are determined solely by how many of the
player's six picks appear among those twenty drawn numbers:

    • 6 matches: stake × 100
    • 5 matches: stake × 20
    • 4 matches: stake × 5
    • 3 matches: stake × 2
    • Fewer than 3: no win

The player's net outcome is the difference between their winnings and
their initial stake.  Results are recorded in the transaction history
along with a short description.  A simple animation reveals the drawn
numbers one by one on the results page.
"""

import os
import cgi
import html
import random
import json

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


def render_form(user, message=""):
    """Output the stake/number selection form."""
    print("Content-type: text/html\n")
    print("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Lucky Six</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <div class="navbar">
        <div>Welcome, {username}</div>
        <div class="nav-links">
            <a href="/cgi-bin/homepage.py">Home</a>
            <a href="/cgi-bin/profile.py">My Profile</a>
            <a href="/cgi-bin/logout.py">Logout</a>
        </div>
    </div>
    <div class="container">
        <h2>Lucky Six</h2>
        {message_block}
        <p>Choose six distinct numbers between 1 and 48 and enter your stake.</p>
        <form action="/cgi-bin/lucky_six.py" method="post">
            <input type="hidden" name="action" value="play">
            <div class="form-group">
                <label for="stake">Stake (credits):</label>
                <input type="number" step="0.01" min="0.01" name="stake" id="stake" required>
            </div>
            <div class="form-group">
                <label>Numbers:</label>
""".format(
        username=html.escape(user["username"]),
        message_block=(f'<div class="message">{html.escape(message)}</div>' if message else ""),
    ))
    # Render six number selectors
    for i in range(1, 7):
        print(
            f"<input type=\"number\" name=\"num{i}\" min=\"1\" max=\"48\" required style=\"width:60px; margin-right:0.5rem;\">"
        )
    print("""
            </div>
            <input class="btn" type="submit" value="Play">
        </form>
    </div>
</body>
</html>
""")


def main():
    sessid = parse_cookie()
    user = utils.get_user_by_sessid(sessid)
    if not user:
        redirect_to_login()
        return
    form = cgi.FieldStorage()
    action = form.getfirst("action", "")
    if action != "play":
        render_form(user)
        return
    # Parse stake
    stake_str = form.getfirst("stake", "0").strip()
    try:
        stake = float(stake_str)
    except ValueError:
        render_form(user, "Invalid stake amount.")
        return
    if stake <= 0:
        render_form(user, "Stake must be positive.")
        return
    if user["money"] < stake:
        render_form(user, "Insufficient balance.")
        return
    # Parse chosen numbers
    try:
        chosen = []
        for i in range(1, 7):
            n = int(form.getfirst(f"num{i}", "0"))
            if n < 1 or n > 48:
                raise ValueError
            chosen.append(n)
    except Exception:
        render_form(user, "Invalid number selection.")
        return
    # Check uniqueness
    if len(set(chosen)) != 6:
        render_form(user, "Numbers must be distinct.")
        return
    # Generate draw
    numbers = list(range(1, 49))
    random.shuffle(numbers)
    # Draw twenty numbers instead of six.  Only the first 20 draws
    # are shown; the order they are drawn does not affect matching.
    drawn = numbers[:20]
    matches = len(set(chosen) & set(drawn))
    # Determine multiplier
    if matches == 6:
        multiplier = 100
    elif matches == 5:
        multiplier = 20
    elif matches == 4:
        multiplier = 5
    elif matches == 3:
        multiplier = 2
    else:
        multiplier = 0
    winnings = stake * multiplier
    net = winnings - stake
    # Update balance
    if not utils.update_balance(user["id"], net):
        render_form(user, "Insufficient balance.")
        return
    # Record transaction
    description = f"Matched {matches} number{'s' if matches != 1 else ''}."
    utils.record_transaction(user["id"], "Lucky Six", stake, net, description)
    # Reload user to update balance
    user = utils.get_user_by_sessid(sessid)
    # Prepare page with animation
    print("Content-type: text/html\n")
    drawn_js = json.dumps(drawn)
    chosen_js = json.dumps(chosen)
    result_text = html.escape(
        f"You matched {matches} number{'s' if matches != 1 else ''}. "
        + (f"You win {winnings:.2f} credits!" if net > 0 else "You lost your stake.")
    )
    # Build hidden inputs for the play‑same form (stake and chosen numbers)
    play_same_inputs = "\n".join([
        f'<input type="hidden" name="num{i+1}" value="{n}">' for i, n in enumerate(chosen)
    ])
    print(f"""
<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <title>Lucky Six Results</title>
    <link rel=\"stylesheet\" href=\"/static/css/style.css\">
    <style>
        /* Drawn number balls as images; border will be coloured for hits */
        .numbers img {{
            display: inline-block;
            width: 50px;
            height: 50px;
            margin: 4px;
            border-radius: 50%;
            border: 2px solid transparent;
            box-sizing: border-box;
        }}
    </style>
</head>
<body>
    <div class=\"navbar\">
        <div>Welcome, {html.escape(user['username'])}</div>
        <div class=\"nav-links\">
            <a href=\"/cgi-bin/homepage.py\">Home</a>
            <a href=\"/cgi-bin/profile.py\">My Profile</a>
            <a href=\"/cgi-bin/logout.py\">Logout</a>
        </div>
    </div>
    <div class=\"container\">
        <h2>Lucky Six Results</h2>
        <p>Drawing numbers…</p>
        <div class=\"numbers\" id=\"drawn\"></div>
        <div id=\"result\" class=\"message\" style=\"display:none; margin-top:1rem;\"></div>
        <p style=\"margin-top:1rem;\">Your numbers: {' '.join(str(n) for n in chosen)}</p>
        <!-- Play Same form: repeats the previous stake and chosen numbers -->
        <form action=\"/cgi-bin/lucky_six.py\" method=\"post\" style=\"display:inline-block; margin-top:1rem;\">
            <input type=\"hidden\" name=\"action\" value=\"play\">
            <input type=\"hidden\" name=\"stake\" value=\"{stake}\">
            {play_same_inputs}
            <button class=\"btn\" type=\"submit\">Play Same</button>
        </form>
        <a href=\"/cgi-bin/lucky_six.py\"><button class=\"btn\" style=\"margin-left:0.5rem;\">Play Again</button></a>
        <a href=\"/cgi-bin/homepage.py\"><button class=\"btn\" style=\"margin-left:0.5rem;\">Back to Home</button></a>
    </div>
    <script>
        const drawn = {drawn_js};
        const chosenNumbers = {chosen_js};
        let index = 0;
        function reveal() {{
            if (index < drawn.length) {{
                const container = document.getElementById('drawn');
                const img = document.createElement('img');
                const num = drawn[index];
                img.src = `/static/images/lucky_numbers/${{num}}.png`;
                img.alt = num;
                if (chosenNumbers.includes(num)) {{
                    img.style.border = '5px solid #2ecc71';
                }}
                container.appendChild(img);
                index++;
                setTimeout(reveal, 500);
            }} else {{
                const resultDiv = document.getElementById('result');
                resultDiv.style.display = 'block';
                resultDiv.textContent = {json.dumps(result_text)};
            }}
        }}
        window.onload = reveal;
    </script>
</body>
</html>
""")


if __name__ == "__main__":
    main()