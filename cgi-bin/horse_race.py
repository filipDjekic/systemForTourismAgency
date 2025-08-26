#!/usr/bin/python3
"""
Horse Race game script.

The player selects one of four pixel horses to back and places a stake.
Each race randomly assigns a running time to the horses.  The horse
with the shortest time wins.  If the player's pick wins, the payout
is three times the stake; otherwise the stake is lost.  The race
animation uses CSS transitions to move the horses across the screen
over their assigned durations.  When the race ends, a message is
displayed indicating the winner and the player's net outcome.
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
    print("Content-type: text/html\n")
    print("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Horse Race</title>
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
        <h2>Horse Race</h2>
        {message_block}
        <p>Select your horse and enter your stake. The winning horse pays three times the stake.</p>
        <form action="/cgi-bin/horse_race.py" method="post">
            <input type="hidden" name="action" value="play">
            <div class="form-group">
                <label for="stake">Stake (credits):</label>
                <input type="number" step="0.01" min="0.01" name="stake" id="stake" required>
            </div>
            <div class="form-group">
                <label for="horse">Choose your horse:</label>
                <select id="horse" name="horse">
                    <option value="0">Red</option>
                    <option value="1">Blue</option>
                    <option value="2">Green</option>
                    <option value="3">Yellow</option>
                </select>
            </div>
            <input class="btn" type="submit" value="Race!">
        </form>
    </div>
</body>
</html>
""".format(
        username=html.escape(user["username"]),
        message_block=(f'<div class="message">{html.escape(message)}</div>' if message else ""),
    ))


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
    # Parse stake and chosen horse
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
    try:
        chosen = int(form.getfirst("horse", "0"))
        if chosen not in [0, 1, 2, 3]:
            raise ValueError
    except Exception:
        render_form(user, "Invalid horse selection.")
        return
    # Assign random durations (lower is faster) for 4 horses between 3 and 6 seconds
    durations = [round(random.uniform(3.0, 6.0), 2) for _ in range(4)]
    winner_index = durations.index(min(durations))
    # Determine outcome
    if chosen == winner_index:
        winnings = stake * 3
        net = winnings - stake
        result_message = f"Your horse won! You win {winnings:.2f} credits."
    else:
        winnings = 0.0
        net = -stake
        result_message = f"Horse {['Red','Blue','Green','Yellow'][winner_index]} won. You lost your stake."
    # Update balance and record transaction
    if not utils.update_balance(user["id"], net):
        render_form(user, "Insufficient balance.")
        return
    description = f"Picked {['Red','Blue','Green','Yellow'][chosen]}, winner was {['Red','Blue','Green','Yellow'][winner_index]}."
    utils.record_transaction(user["id"], "Horse Race", stake, net, description)
    # Reload user
    user = utils.get_user_by_sessid(sessid)
    # Build race page
    print("Content-type: text/html\n")
    durations_js = json.dumps(durations)
    result_js = json.dumps(result_message)
    chosen_js = json.dumps(chosen)
    winner_js = json.dumps(winner_index)
    print(f"""
<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <title>Horse Race Results</title>
    <link rel=\"stylesheet\" href=\"/static/css/style.css\">
    <style>
        .track {{
            position: relative;
            width: 100%;
            height: 60px;
            margin-bottom: 1rem;
            background-color: #263238;
            border: 1px solid #37474f;
            overflow: hidden;
        }}
        .horse {{
            position: absolute;
            top: 10px;
            left: 0;
            width: 50px;
            height: 40px;
        }}
        .horse img {{
            width: 100%;
            height: 100%;
            image-rendering: pixelated;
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
        <h2>Horse Race</h2>
        <div id=\"tracks\"></div>
        <div id=\"race-result\" class=\"message\" style=\"display:none;\"></div>
        <!-- Form for playing the same bet and horse again -->
        <form action=\"/cgi-bin/horse_race.py\" method=\"post\" style=\"display:inline-block; margin-top:0.5rem;\">
            <input type=\"hidden\" name=\"action\" value=\"play\">
            <input type=\"hidden\" name=\"stake\" value=\"{stake}\">
            <input type=\"hidden\" name=\"horse\" value=\"{chosen}\">
            <button class=\"btn\" type=\"submit\">Play Same</button>
        </form>
        <a href=\"/cgi-bin/horse_race.py\"><button class=\"btn\" style=\"margin-left:0.5rem;\">Race Again</button></a>
        <a href=\"/cgi-bin/homepage.py\"><button class=\"btn\" style=\"margin-left:0.5rem;\">Back to Home</button></a>
    </div>
    <script>
        const durations = {durations_js};
        const chosenHorse = {chosen_js};
        const winner = {winner_js};
        const colours = ['red','blue','green','yellow'];
        const tracksDiv = document.getElementById('tracks');
        // Create four tracks with horses
        durations.forEach((dur, idx) => {{
            const track = document.createElement('div');
            track.className = 'track';
            const horse = document.createElement('div');
            horse.className = 'horse';
            const img = document.createElement('img');
            img.src = `/static/images/horse_${{colours[idx]}}.png`;
            img.alt = colours[idx] + ' horse';
            horse.appendChild(img);
            track.appendChild(horse);
            tracksDiv.appendChild(track);
            // Trigger the transition in the next tick
            setTimeout(() => {{
                horse.style.transition = `transform ${{dur}}s linear`;
                horse.style.transform = 'translateX(85%)';
            }}, 100);
        }});
        // Determine when race ends
        const maxDur = Math.max(...durations);
        setTimeout(() => {{
            const resultDiv = document.getElementById('race-result');
            resultDiv.style.display = 'block';
            resultDiv.textContent = {result_js};
        }}, (maxDur + 0.1) * 1000);
    </script>
</body>
</html>
""")


if __name__ == "__main__":
    main()