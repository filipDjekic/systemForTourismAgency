#!/usr/bin/python3
"""
Utility functions for the seminarski web application.

This module centralises database access and common helpers used across
the various CGI scripts.  It encapsulates connection handling, user
authentication and session management, password hashing, and helper
functions to record transactions and update balances.
"""

import os
import sqlite3
import hashlib
import random
import string
from contextlib import closing
from datetime import datetime

# The SQLite database lives in the parent directory under the ``data``
# subfolder.  If the data directory does not exist it will be
# created on demand by ``init_db``.  Separating the database from the
# CGI scripts avoids accidentally serving the database file over HTTP.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_FILE = os.path.join(DATA_DIR, "seminarski.db")


def get_connection():
    # ensure the data directory exists
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    # return rows as dicts for convenience
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        # Create users table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                money REAL NOT NULL DEFAULT 0,
                sessid TEXT
            )
            """
        )
        # Create transactions table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                game TEXT NOT NULL,
                stake REAL NOT NULL,
                outcome REAL NOT NULL,
                description TEXT NOT NULL,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        # Insert a default admin account for convenience if it does not exist
        cur.execute("SELECT COUNT(*) AS n FROM users WHERE username = ?", ("admin",))
        if cur.fetchone()["n"] == 0:
            password_hash = hash_password("admin")
            cur.execute(
                "INSERT INTO users (username, password, email, money) VALUES (?, ?, ?, ?)",
                ("admin", password_hash, "admin@example.com", 100.0),
            )
        conn.commit()


def hash_password(password: str) -> str:
    """Return a hexadecimal SHA‑256 hash of the given password string."""
    return hashlib.sha256(password.encode("utf‑8")).hexdigest()


def generate_sessid(length: int = 14) -> str:
    """Generate a random numeric session identifier of ``length`` digits.

    Sessions in this application are represented by 14‑digit numbers to
    align with the course specification.  Only digits are used to keep
    cookies simple and to match the format expected by the login
    routines.  Passing a different ``length`` allows easy testing.
    """
    return "".join(random.choice(string.digits) for _ in range(length))


def get_user_by_sessid(sessid: str):
    """Return a user row given a session identifier or ``None``.

    If ``sessid`` is falsy or not exactly 14 digits, ``None`` is returned.
    Otherwise the users table is queried for a matching sessid.  The
    returned row behaves like a dictionary.
    """
    if not sessid or not (len(sessid) == 14 and sessid.isdigit()):
        return None
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE sessid = ?", (sessid,))
        row = cur.fetchone()
        return row


def set_user_sessid(user_id: int, sessid: str):
    """Assign a session id to a user.

    Any previous session id for the user will be replaced.  Passing
    ``sessid`` as ``None`` clears the session (used during logout).
    """
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE users SET sessid = ? WHERE id = ?", (sessid, user_id))
        conn.commit()


def authenticate(username: str, password: str):
    """Return a user row if credentials are correct, otherwise ``None``.

    Usernames are case‑sensitive.  Passwords are compared using the
    hashed value stored in the database.  A missing user or mismatch
    returns ``None``.
    """
    if not username or not password:
        return None
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row and row["password"] == hash_password(password):
            return row
        return None


def register_user(username: str, email: str, password: str) -> str:
    """Attempt to register a new user.

    Returns an empty string on success.  If registration fails the
    returned string contains a human readable error message.  Basic
    validation is performed: usernames must be at least 3 characters,
    passwords at least 6 characters, and emails must contain an '@'.
    Duplicate usernames or emails will also raise an error.  The
    initial balance for new users is zero.
    """
    # basic validation
    if len(username) < 3:
        return "Username must be at least 3 characters long."
    if len(password) < 6:
        return "Password must be at least 6 characters long."
    if "@" not in email or "." not in email:
        return "Email address appears invalid."
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        # check for duplicate username or email
        cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            return "Username already exists."
        cur.execute("SELECT 1 FROM users WHERE email = ?", (email,))
        if cur.fetchone():
            return "Email already registered."
        cur.execute(
            "INSERT INTO users (username, password, email, money) VALUES (?, ?, ?, ?)",
            (username, hash_password(password), email, 0.0),
        )
        conn.commit()
    return ""


def update_balance(user_id: int, amount: float):
    """Add ``amount`` to the user's balance.

    ``amount`` may be positive (deposit or winnings) or negative (stakes).
    The user's balance is updated atomically.  The function returns
    ``True`` if the update succeeds and ``False`` if the user does not
    exist or the resulting balance would be negative.  Negative
    balances are not permitted; the update will be rolled back.
    """
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT money FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return False
        new_balance = row["money"] + amount
        if new_balance < 0:
            return False
        cur.execute("UPDATE users SET money = ? WHERE id = ?", (new_balance, user_id))
        conn.commit()
    return True

# --- Session management helpers ---

def clear_all_sessions():
    """Clear the session identifier for all users.

    Sometimes it is useful to expire every session in the database at once,
    for example when logging out a user and wanting to ensure there are no
    lingering sessions.  This helper simply sets ``sessid`` to NULL for
    every row in the ``users`` table.  It does not return any value.
    """
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE users SET sessid = NULL WHERE sessid IS NOT NULL")
        conn.commit()


def record_transaction(user_id: int, game: str, stake: float, outcome: float, description: str):
    """Insert a transaction row for a completed game.

    ``stake`` is the initial bet.  ``outcome`` is the net result from
    the player's perspective: positive values indicate winnings,
    negative values indicate a loss equal to the stake, and zero
    indicates a push.  ``description`` is a short textual summary of
    the outcome (e.g. "Hit 4/6 numbers", "Won with 21 vs 20").
    """
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO transactions (user_id, game, stake, outcome, description, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, game, stake, outcome, description, datetime.utcnow().isoformat()),
        )
        conn.commit()


def get_transaction_history(user_id: int):
    """Return a list of all transactions for a given user ordered by descending id."""
    with closing(get_connection()) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM transactions WHERE user_id = ? ORDER BY id DESC", (user_id,)
        )
        return cur.fetchall()
