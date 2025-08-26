import os
import cgi
import html
import random
import json

import utils


SUITS = ['S', 'H', 'D', 'C']
RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']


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


def compute_score(hand):
    """Compute blackjack hand total.  Aces count as 11 or 1 as needed."""
    total = 0
    aces = 0
    for card in hand:
        rank = card[:-1]  # e.g. 'A', '10', 'Q'
        if rank in ['J', 'Q', 'K']:
            total += 10
        elif rank == 'A':
            aces += 1
            total += 11
        else:
            total += int(rank)
    # Adjust for aces
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total


def deal_card():
    """Return a random card code (e.g. 'A♠', '10♦')."""
    rank = random.choice(RANKS)
    suit = random.choice(SUITS)
    return f"{rank}{suit}"


def render_stake_form(user, message=""):
    print("Content-type: text/html\n")
    print("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Blackjack</title>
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
        <h2>Blackjack</h2>
        {message_block}
        <p>Enter your stake to start playing.</p>
        <form action="/cgi-bin/blackjack.py" method="post">
            <input type="hidden" name="action" value="deal">
            <div class="form-group">
                <label for="stake">Stake (credits):</label>
                <input type="number" step="0.01" min="0.01" id="stake" name="stake" required>
            </div>
            <input class="btn" type="submit" value="Deal Cards">
        </form>
    </div>
</body>
</html>
""".format(
        username=html.escape(user["username"]),
        message_block=(f'<div class="message">{html.escape(message)}</div>' if message else ""),
    ))


def render_game(user, stake, player_hand, dealer_hand, message="", finished=False):
    """Render the in‑progress or final game state."""
    player_total = compute_score(player_hand)
    dealer_total = compute_score(dealer_hand)
    hidden = not finished
    # Prepare common pieces for the template
    username = html.escape(user["username"])
    message_block = f'<div class="message">{html.escape(message)}</div>' if message else ""
    dealer_label = dealer_total if finished else '?'
    # Start of page
    print("Content-type: text/html\n")
    print(f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Blackjack</title>
    <link rel="stylesheet" href="/static/css/style.css">
    <style>
        .cards {{
            display: flex;
            gap: 0.5rem;
        }}
        .card {{
            width: 60px;
            height: 90px;
            background-color: #263238;
            color: #eceff1;
            border: 1px solid #37474f;
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.2rem;
        }}
    </style>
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
        <h2>Blackjack</h2>
        {message_block}
        <h3>Your Hand ({player_total})</h3>
        <div class="cards">
""")
    # Player cards
    for card in player_hand:
        print(f'<div class="card">{html.escape(card)}</div>')
    # Dealer section
    print(f"""
        </div>
        <h3>Dealer's Hand ({dealer_label})</h3>
        <div class="cards">
""")
    for i, card in enumerate(dealer_hand):
        if i == 1 and hidden:
            print('<div class="card">?</div>')
        else:
            print(f'<div class="card">{html.escape(card)}</div>')
    print("""
        </div>
""")
    # Show actions
    if not finished:
        # Encode hands in hidden fields
        ph = ",".join(player_hand)
        dh = ",".join(dealer_hand)
        print(f"""
        <form action="/cgi-bin/blackjack.py" method="post">
            <input type="hidden" name="stake" value="{stake}">
            <input type="hidden" name="player" value="{ph}">
            <input type="hidden" name="dealer" value="{dh}">
            <input class="btn" type="submit" name="action" value="Hit">
            <input class="btn" type="submit" name="action" value="Stand">
            <input class="btn" type="submit" name="action" value="Fold">
        </form>
        """)
    else:
        print(f"""
        <form action="/cgi-bin/blackjack.py" method="post" style="display:inline-block;">
            <input type="hidden" name="action" value="deal">
            <input type="hidden" name="stake" value="{stake}">
            <button class="btn" type="submit">Play Same</button>
        </form>
        <a href="/cgi-bin/blackjack.py"><button class="btn" style="margin-left:0.5rem;">Play Again</button></a>
        <a href="/cgi-bin/homepage.py"><button class="btn" style="margin-left:0.5rem;">Back to Home</button></a>
        """)
    # Close container and body
    print("""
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
    action = form.getfirst("action", "").strip()
    # New game: show stake form
    if action == "":
        render_stake_form(user)
        return
    # Start dealing
    if action == "deal":
        stake_str = form.getfirst("stake", "0").strip()
        try:
            stake = float(stake_str)
        except ValueError:
            render_stake_form(user, "Invalid stake amount.")
            return
        if stake <= 0:
            render_stake_form(user, "Stake must be positive.")
            return
        if user["money"] < stake:
            render_stake_form(user, "Insufficient balance.")
            return
        # Deduct stake immediately (will be returned if push or win)
        if not utils.update_balance(user["id"], -stake):
            render_stake_form(user, "Insufficient balance.")
            return
        # Initial deal
        player_hand = [deal_card(), deal_card()]
        dealer_hand = [deal_card(), deal_card()]
        # Check for natural blackjack
        player_total = compute_score(player_hand)
        dealer_total = compute_score(dealer_hand)
        if player_total == 21:
            # Natural blackjack: pays 2.5× stake
            winnings = stake * 2.5
            net = winnings
            utils.update_balance(user["id"], winnings)
            utils.record_transaction(user["id"], "Blackjack", stake, net, "Player blackjack")
            user = utils.get_user_by_sessid(sessid)
            render_game(user, stake, player_hand, dealer_hand, message=f"Blackjack! You win {winnings:.2f} credits.", finished=True)
            return
        # Otherwise continue game
        render_game(user, stake, player_hand, dealer_hand)
        return
    # Continuation: Hit or Stand
    stake = float(form.getfirst("stake", "0"))
    player_hand = form.getfirst("player", "").split(",") if form.getfirst("player") else []
    dealer_hand = form.getfirst("dealer", "").split(",") if form.getfirst("dealer") else []
    # Validate lists
    if not player_hand or not dealer_hand:
        render_stake_form(user, "Invalid game state.")
        return
    # Hit action
    if action == "Hit":
        player_hand.append(deal_card())
        total = compute_score(player_hand)
        if total > 21:
            # Player busts: loses stake
            net = -stake
            # Stake was already deducted on deal; nothing to add
            utils.record_transaction(user["id"], "Blackjack", stake, net, "Player bust")
            render_game(user, stake, player_hand, dealer_hand, message=f"Bust! You lose your stake.", finished=True)
            return
        # Otherwise continue
        render_game(user, stake, player_hand, dealer_hand)
        return
    # Fold action: player gives up and loses the stake
    if action == "Fold":
        # The stake was already deducted at deal time.  Record the loss and
        # reveal dealer's hand without drawing additional cards.
        utils.record_transaction(user["id"], "Blackjack", stake, -stake, "Player fold")
        # Show finished game
        render_game(user, stake, player_hand, dealer_hand, message="You folded. You lose your stake.", finished=True)
        return
    # Stand action
    if action == "Stand":
        # Dealer reveals and draws until 17 or more
        while compute_score(dealer_hand) < 17:
            dealer_hand.append(deal_card())
        player_total = compute_score(player_hand)
        dealer_total = compute_score(dealer_hand)
        if dealer_total > 21 or player_total > dealer_total:
            # Player wins: pays 2× stake (i.e. net = +stake)
            winnings = stake * 2
            net = winnings
            utils.update_balance(user["id"], winnings)
            utils.record_transaction(user["id"], "Blackjack", stake, net, "Player win")
            message = f"You win {winnings:.2f} credits!"
        elif dealer_total == player_total:
            # Push: return stake
            net = stake  # stake returned
            utils.update_balance(user["id"], stake)
            utils.record_transaction(user["id"], "Blackjack", stake, 0.0, "Push")
            message = "Push! Your stake is returned."
        else:
            # Dealer wins: stake already deducted (net = -stake)
            utils.record_transaction(user["id"], "Blackjack", stake, -stake, "Dealer win")
            message = "Dealer wins. You lose your stake."
        user = utils.get_user_by_sessid(sessid)
        render_game(user, stake, player_hand, dealer_hand, message=message, finished=True)
        return
    # Unknown action
    render_stake_form(user, "Unknown action.")


if __name__ == "__main__":
    main()