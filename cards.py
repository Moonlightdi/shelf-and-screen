# Library cards: a way to keep your shelf on every device without an account.
#
# A card is just a random number, like MOON-7KQ2-M9XA. Whoever has the number
# can open the card, so it works like a key. The site never asks for a name,
# an email or a password, so there is nothing personal to leak.
import json
import secrets
import time
from datetime import datetime, timezone

from flask import Blueprint, jsonify, render_template, request

from app import count, notes_db

cards = Blueprint("cards", __name__)

# no 0/O, 1/I/L: easy to read aloud and to copy by hand
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
MAX_SIZE = 200_000          # bytes of saved data per card
TRIES_PER_HOUR = 30         # wrong card numbers one address may try in an hour
wrong_tries = {}            # address -> list of times of wrong tries


def new_code():
    """MOON-XXXX-XXXX: 31^8, almost a trillion possible cards"""
    part = lambda: "".join(secrets.choice(ALPHABET) for _ in range(4))
    return f"MOON-{part()}-{part()}"


def clean_code(code):
    """Accept 'moon 7kq2 m9xa' as well as 'MOON-7KQ2-M9XA'"""
    letters = "".join(ch for ch in code.upper() if ch.isalnum())
    if letters.startswith("MOON"):
        letters = letters[4:]
    if len(letters) != 8 or any(ch not in ALPHABET for ch in letters):
        return None
    return f"MOON-{letters[:4]}-{letters[4:]}"


def cards_table(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS cards (
            code TEXT PRIMARY KEY,
            created TEXT NOT NULL,
            updated TEXT NOT NULL,
            data TEXT NOT NULL
        )
    """)


def too_many_wrong_tries():
    """Guessing someone else's number should be hopeless: slow down whoever keeps missing"""
    who = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
    now = time.time()
    recent = [t for t in wrong_tries.get(who, []) if now - t < 3600]
    wrong_tries[who] = recent
    return who, len(recent) >= TRIES_PER_HOUR


def read_data():
    """The saved things sent by the browser, checked before they are stored"""
    body = request.get_json(silent=True) or {}
    data = body.get("data", {})
    if not isinstance(data, dict):
        return None
    text = json.dumps(data, ensure_ascii=False)
    if len(text.encode("utf-8")) > MAX_SIZE:
        return None
    return text


@cards.route("/card")
def card_page():
    count("card")
    return render_template("card.html")


@cards.route("/api/card", methods=["POST"])
def create_card():
    data = read_data()
    if data is None:
        return jsonify({"error": "too much data"}), 400
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db = notes_db()
    cards_table(db)
    while True:
        code = new_code()
        if not db.execute("SELECT 1 FROM cards WHERE code = ?", (code,)).fetchone():
            break
    db.execute("INSERT INTO cards (code, created, updated, data) VALUES (?, ?, ?, ?)", (code, now, now, data))
    db.commit()
    db.close()
    count("card_new")
    return jsonify({"code": code, "created": now})


@cards.route("/api/card/<code>", methods=["GET"])
def open_card(code):
    who, blocked = too_many_wrong_tries()
    if blocked:
        return jsonify({"error": "too many tries, wait an hour"}), 429
    code = clean_code(code)
    db = notes_db()
    cards_table(db)
    row = db.execute("SELECT code, created, data FROM cards WHERE code = ?", (code,)).fetchone() if code else None
    db.close()
    if not row:
        wrong_tries.setdefault(who, []).append(time.time())
        return jsonify({"error": "no such card"}), 404
    return jsonify({"code": row["code"], "created": row["created"], "data": json.loads(row["data"])})


@cards.route("/api/card/<code>", methods=["PUT"])
def save_card(code):
    code = clean_code(code)
    data = read_data()
    if not code or data is None:
        return jsonify({"error": "bad card or too much data"}), 400
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db = notes_db()
    cards_table(db)
    changed = db.execute("UPDATE cards SET data = ?, updated = ? WHERE code = ?", (data, now, code)).rowcount
    db.commit()
    db.close()
    if not changed:
        return jsonify({"error": "no such card"}), 404
    return jsonify({"saved": now})


def card_count():
    """For the admin page: how many readers have a card"""
    db = notes_db()
    cards_table(db)
    total = db.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
    db.close()
    return total
