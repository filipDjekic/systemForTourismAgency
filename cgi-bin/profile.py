#!/usr/bin/python3
"""
User profile page for the seminarski application.

Displays the current user's credentials and account balance, allows
depositing additional credits, and shows a history of all past
transactions.  Access is protected by the session cookie.  Deposits
are recorded in the transactions table for completeness.
"""

import os
import cgi
import html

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
    form = cgi.FieldStorage()
    method = os.environ.get("REQUEST_METHOD", "GET").upper()
    message = ""
    # Handle deposit submission
    if method == "POST":
        amount_str = form.getfirst("deposit", "").strip()
        try:
            amount = float(amount_str)
            if amount <= 0:
                message = "Amount must be positive."
            else:
                # Update balance and record as transaction
                if utils.update_balance(user["id"], amount):
                    utils.record_transaction(
                        user["id"],
                        "Deposit",
                        0.0,
                        amount,
                        "Added {:.2f} credits".format(amount),
                    )
                    # Reload user
                    user = utils.get_user_by_sessid(sessid)
                    message = "Successfully added {:.2f} credits.".format(amount)
                else:
                    message = "Failed to update balance."
        except ValueError:
            message = "Invalid amount."
    # Fetch updated transaction history
    history = utils.get_transaction_history(user["id"])
    print("Content-type: text/html\n")
    print("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>My Profile</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <div class="navbar">
        <div>Welcome, {username}</div>
        <div class="nav-links">
            <a href="/cgi-bin/homepage.py">Home</a>
            <a href="/cgi-bin/logout.py">Logout</a>
        </div>
    </div>
    <div class="container">
        <h2>Profile</h2>
        {message_block}
        <h3>Credentials</h3>
        <p><strong>Username:</strong> {username}</p>
        <p><strong>Email:</strong> {email}</p>
        <p><strong>Balance:</strong> {balance:.2f} credits</p>
        <h3>Add Credits</h3>
        <form action="/cgi-bin/profile.py" method="post">
            <div class="form-group">
                <label for="deposit">Amount:</label>
                <input type="number" step="0.01" min="0" id="deposit" name="deposit" required>
            </div>
            <input class="btn" type="submit" value="Add Credits">
        </form>
        <h3>Transaction History</h3>
        <table class="table">
            <tr><th>Game</th><th>Stake</th><th>Outcome</th><th>Description</th><th>Timestamp</th></tr>
""".format(
        username=html.escape(user["username"]),
        email=html.escape(user["email"]),
        balance=user["money"],
        message_block=(f'<div class="message">{html.escape(message)}</div>' if message else ""),
    ))
    # Print transactions
    for row in history:
        # Format stake and outcome with signs
        stake = "{:.2f}".format(row["stake"])
        outcome = row["outcome"]
        outcome_str = "{:+.2f}".format(outcome)
        print(
            "<tr><td>{game}</td><td>{stake}</td><td>{outcome}</td><td>{desc}</td><td>{ts}</td></tr>".format(
                game=html.escape(row["game"]),
                stake=stake,
                outcome=outcome_str,
                desc=html.escape(row["description"]),
                ts=html.escape(row["timestamp"]),
            )
        )
    print("""
        </table>
    </div>
</body>
</html>
""")


if __name__ == "__main__":
    main()