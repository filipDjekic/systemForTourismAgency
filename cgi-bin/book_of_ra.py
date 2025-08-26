#!/usr/bin/python3
"""
Book of Ra slot machine game.

This simple slot machine features a three‑reel, three‑row grid of
icons inspired by the classic Book of Ra theme.  The player places
a stake and spins the reels.  Only the middle horizontal payline is
evaluated for winnings.  A three‑of‑a‑kind pays according to the
symbol's multiplier, while a pair returns half the stake.  The net
outcome is recorded in the transaction history.  The spin animation
randomly cycles through symbols before settling on the predetermined
result.
"""

import os
import cgi
import html
import random
import json

import utils


SYMBOLS = [
    {"name": "book", "image": "/static/images/book.png", "multiplier": 10},
    {"name": "pharaoh", "image": "/static/images/pharaoh.png", "multiplier": 5},
    {"name": "scarab", "image": "/static/images/scarab.png", "multiplier": 4},
    {"name": "statue", "image": "/static/images/statue.png", "multiplier": 3},
    {"name": "snake", "image": "/static/images/snake.png", "multiplier": 2},
    {"name": "seven", "image": "/static/images/seven.png", "multiplier": 8},
]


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
    <title>Book of Ra Slot</title>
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
        <h2>Book of Ra Slot</h2>
        {message_block}
        <p>Enter your stake and spin the reels. Only the middle row counts towards your win.</p>
        <form action="/cgi-bin/book_of_ra.py" method="post">
            <input type="hidden" name="action" value="play">
            <div class="form-group">
                <label for="stake">Stake (credits):</label>
                <input type="number" step="0.01" min="0.01" name="stake" id="stake" required>
            </div>
            <input class="btn" type="submit" value="Spin">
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
    # Generate a 3x3 matrix of random symbols (represented by indices into SYMBOLS)
    matrix = [[random.randrange(len(SYMBOLS)) for _ in range(3)] for _ in range(3)]
    # Evaluate middle row (row index 1)
    middle = matrix[1]
    # Count occurrences of each symbol index in middle row
    counts = {}
    for idx in middle:
        counts[idx] = counts.get(idx, 0) + 1
    # Determine payout
    payout = 0.0
    description = "No win"
    for idx, count in counts.items():
        if count == 3:
            payout = stake * SYMBOLS[idx]["multiplier"]
            description = f"Three {SYMBOLS[idx]['name']}s"
            break
    else:
        # check for a pair
        for idx, count in counts.items():
            if count == 2:
                payout = stake * 0.5
                description = f"Two {SYMBOLS[idx]['name']}s"
                break
    net = payout - stake
    # Update balance
    if not utils.update_balance(user["id"], net):
        render_form(user, "Insufficient balance.")
        return
    # Record transaction
    utils.record_transaction(user["id"], "Book of Ra Slot", stake, net, description)
    # Reload user
    user = utils.get_user_by_sessid(sessid)
    # Prepare results page with animation
    print("Content-type: text/html\n")
    matrix_js = json.dumps(matrix)
    symbols_js = json.dumps(SYMBOLS)
    result_msg = (
        f"{description}. You win {payout:.2f} credits!" if net > 0 else "No winning combinations. You lost your stake."
    )
    result_msg_js = json.dumps(result_msg)
    print(f"""
<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <title>Book of Ra Result</title>
    <link rel=\"stylesheet\" href=\"/static/css/style.css\">
    <style>
        .slot-grid {{
            display: grid;
            grid-template-columns: repeat(3, 80px);
            grid-template-rows: repeat(3, 80px);
            gap: 4px;
            justify-content: center;
            margin-bottom: 1rem;
        }}
        .slot-grid img {{
            width: 80px;
            height: 80px;
            border: 1px solid #37474f;
            background-color: #263238;
            padding: 4px;
            box-sizing: border-box;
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
        <h2>Book of Ra Slot</h2>
        <div class=\"slot-grid\" id=\"grid\"></div>
        <div id=\"slot-result\" class=\"message\" style=\"display:none;\"></div>
        <!-- Play Same form: reuse the same stake for another spin -->
        <form action=\"/cgi-bin/book_of_ra.py\" method=\"post\" style=\"display:inline-block; margin-top:0.5rem;\">
            <input type=\"hidden\" name=\"action\" value=\"play\">
            <input type=\"hidden\" name=\"stake\" value=\"{stake}\">
            <button class=\"btn\" type=\"submit\">Play Same</button>
        </form>
        <a href=\"/cgi-bin/book_of_ra.py\"><button class=\"btn\" style=\"margin-left:0.5rem;\">Spin Again</button></a>
        <a href=\"/cgi-bin/homepage.py\"><button class=\"btn\" style=\"margin-left:0.5rem;\">Back to Home</button></a>
    </div>
    <script>
        const matrix = {matrix_js};
        const symbols = {symbols_js};
        const grid = document.getElementById('grid');
        // create 9 image elements
        const cells = [];
        for (let i = 0; i < 9; i++) {{
            const img = document.createElement('img');
            grid.appendChild(img);
            cells.push(img);
        }}
        // Preload images list
        const symbolImages = symbols.map(s => s.image);
        // spinning animation
        let spins = 15; // number of frame changes before stopping
        let count = 0;
        const interval = setInterval(() => {{
            for (let i = 0; i < 9; i++) {{
                const idx = Math.floor(Math.random() * symbolImages.length);
                cells[i].src = symbolImages[idx];
            }}
            count++;
            if (count >= spins) {{
                clearInterval(interval);
                // set final matrix
                let k = 0;
                for (let r = 0; r < 3; r++) {{
                    for (let c = 0; c < 3; c++) {{
                        const symIdx = matrix[r][c];
                        cells[k].src = symbols[symIdx].image;
                        k++;
                    }}
                }}
                document.getElementById('slot-result').style.display = 'block';
                document.getElementById('slot-result').textContent = {result_msg_js};
            }}
        }}, 100);
    </script>
</body>
</html>
""")


if __name__ == "__main__":
    main()