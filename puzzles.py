# Emoji books: the daily game. Five classics a day, each told in a few emojis.
# A miss gives a clue (the year, then the author); the answer opens the book, which is free to read here.
# The answers stay on the server, so the game can't be won by looking at the page's code.
import random
from datetime import date

from flask import Blueprint, jsonify, render_template, request

from app import count, search_book

puzzles = Blueprint("puzzles", __name__)

# (title, author, year first published, emojis). Mostly books that are free to read on the site.
BOOKS = [
    ("Moby-Dick", "Herman Melville", 1851, "🐋⚓🌊🦵😤"),
    ("Frankenstein", "Mary Shelley", 1818, "🧪⚡🧟👨‍🔬❄️"),
    ("Dracula", "Bram Stoker", 1897, "🧛🏰🦇🌕🧄"),
    ("Pride and Prejudice", "Jane Austen", 1813, "👒💃🕺🤨💍"),
    ("Alice's Adventures in Wonderland", "Lewis Carroll", 1865, "🐇⏰🎩🍄☕"),
    ("The Adventures of Sherlock Holmes", "Arthur Conan Doyle", 1892, "🕵️🔍🎻🌫️🧩"),
    ("Romeo and Juliet", "William Shakespeare", 1597, "💑🌹🏰🗡️🧪"),
    ("The Wonderful Wizard of Oz", "L. Frank Baum", 1900, "🌪️👠🦁🤖🌾"),
    ("Peter Pan", "J. M. Barrie", 1911, "🧚👦🏴‍☠️🐊⏰"),
    ("Treasure Island", "Robert Louis Stevenson", 1883, "🏴‍☠️🗺️🦜💰🏝️"),
    ("Strange Case of Dr Jekyll and Mr Hyde", "Robert Louis Stevenson", 1886, "👨‍⚕️🧪😇➡️😈"),
    ("Twenty Thousand Leagues Under the Seas", "Jules Verne", 1870, "🌊⬇️🐙🧭🐚"),
    ("Around the World in Eighty Days", "Jules Verne", 1872, "🌍8️⃣0️⃣📅🚂"),
    ("The Time Machine", "H. G. Wells", 1895, "⏳⚙️🕰️➡️🌍"),
    ("The War of the Worlds", "H. G. Wells", 1898, "👽🛸🔥🏙️🦠"),
    ("The Invisible Man", "H. G. Wells", 1897, "👻🕶️🤕🧥🎩"),
    ("Little Women", "Louisa May Alcott", 1868, "👧👧👧👧✍️🎄"),
    ("The Picture of Dorian Gray", "Oscar Wilde", 1890, "🖼️😇👴😈🌹"),
    ("Jane Eyre", "Charlotte Brontë", 1847, "👩‍🏫🏚️🔥🕯️💍"),
    ("Wuthering Heights", "Emily Brontë", 1847, "🌬️⛰️💔👻🏚️"),
    ("A Christmas Carol", "Charles Dickens", 1843, "🎄👴💰👻👻👻"),
    ("Great Expectations", "Charles Dickens", 1861, "👦💰👰🕰️🎂"),
    ("Oliver Twist", "Charles Dickens", 1838, "👦🥣🙏➕🎩"),
    ("The Adventures of Tom Sawyer", "Mark Twain", 1876, "👦🖌️🏚️🕳️🏝️"),
    ("Adventures of Huckleberry Finn", "Mark Twain", 1884, "👦🛶🌊🌙🎣"),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle", 1902, "🐕🔥🌫️🕵️🏚️"),
    ("The Jungle Book", "Rudyard Kipling", 1894, "👦🐻🐍🐅🌴"),
    ("Robinson Crusoe", "Daniel Defoe", 1719, "🏝️🧔👣🦜⛵"),
    ("Gulliver's Travels", "Jonathan Swift", 1726, "🧍‍♂️🧵🐜🐜🏝️"),
    ("The Count of Monte Cristo", "Alexandre Dumas", 1844, "⛓️🏰💎🗡️😤"),
    ("The Three Musketeers", "Alexandre Dumas", 1844, "🤺🤺🤺➕1️⃣👑"),
    ("Les Misérables", "Victor Hugo", 1862, "🥖👮🕯️👧🎶"),
    ("The Hunchback of Notre-Dame", "Victor Hugo", 1831, "🔔⛪💃🐐❤️"),
    ("Don Quixote", "Miguel de Cervantes", 1605, "🐴🛡️🌬️⚔️🤪"),
    ("The Odyssey", "Homer", -700, "🚢🌊👁️🐑🏠"),
    ("Grimms' Fairy Tales", "Brothers Grimm", 1812, "🍎👸🐺🏠🍬"),
    ("Heidi", "Johanna Spyri", 1881, "👧🏔️🐐🧀👴"),
    ("Black Beauty", "Anna Sewell", 1877, "🐴🖤🏇❤️"),
    ("The Secret Garden", "Frances Hodgson Burnett", 1911, "🔑🚪🌹👧🐦"),
    ("Anne of Green Gables", "L. M. Montgomery", 1908, "👩‍🦰🏡🌳📚🍰"),
    ("The Call of the Wild", "Jack London", 1903, "🐕❄️🛷🐺⛏️"),
    ("White Fang", "Jack London", 1906, "🐺❄️🐕🏠❤️"),
    ("The Phantom of the Opera", "Gaston Leroux", 1910, "🎭🎶🕯️👻🎹"),
    ("The Legend of Sleepy Hollow", "Washington Irving", 1820, "🐴🎃🌙😱🍂"),
    ("The Adventures of Pinocchio", "Carlo Collodi", 1883, "🌲👦🤥👃🐋"),
    ("The Metamorphosis", "Franz Kafka", 1915, "🛏️🐛😱🍎🚪"),
    ("Hamlet", "William Shakespeare", 1603, "💀🤔👑🗡️👻"),
    ("Macbeth", "William Shakespeare", 1623, "🧙‍♀️🧙‍♀️🧙‍♀️👑🗡️"),
    ("The Scarlet Letter", "Nathaniel Hawthorne", 1850, "🅰️❤️⛪👶🌲"),
    ("The Great Gatsby", "F. Scott Fitzgerald", 1925, "💰🥂🏠💚🚗"),
    ("Emma", "Jane Austen", 1815, "👩💘🤝🙅‍♀️🎀"),
    ("The Wind in the Willows", "Kenneth Grahame", 1908, "🐸🐀🦡🚗🌾"),
    ("The Importance of Being Earnest", "Oscar Wilde", 1895, "👨👨🎭🍰👜"),
    ("Winnie-the-Pooh", "A. A. Milne", 1926, "🐻🍯🐷🐯🎈"),
    ("Journey to the Center of the Earth", "Jules Verne", 1864, "🌋⬇️🦖🍄🌍"),
    ("The Lost World", "Arthur Conan Doyle", 1912, "🦕🌴🧔🗺️📸"),
    ("Siddhartha", "Hermann Hesse", 1922, "🧘🌊🛶🌸🕊️"),
    ("The Tale of Peter Rabbit", "Beatrix Potter", 1902, "🐇🥕🧥👨‍🌾🥬"),
    ("One Thousand and One Nights", "Anonymous", 800, "🧞🏮🐫🌙📖"),
    ("The Merry Adventures of Robin Hood", "Howard Pyle", 1883, "🏹🌳💰➡️🧑‍🤝‍🧑"),
    ("Le Morte d'Arthur", "Thomas Malory", 1485, "⚔️⛰️👑🛡️🧙"),
    ("The Swiss Family Robinson", "Johann David Wyss", 1812, "👨‍👩‍👦‍👦🏝️🌳🏠🐘"),
    ("Sense and Sensibility", "Jane Austen", 1811, "👭🧠❤️☔💌"),
    ("The Raven and Other Poems", "Edgar Allan Poe", 1845, "🐦🚪🌙🕯️💀"),
    ("The Prince", "Niccolò Machiavelli", 1532, "🦊🦁👑♟️📜"),
    ("Kidnapped", "Robert Louis Stevenson", 1886, "👦⛵⛰️🗡️🏃"),
    ("A Little Princess", "Frances Hodgson Burnett", 1905, "👧👑🏫🕯️🐒"),
    ("The Velveteen Rabbit", "Margery Williams", 1922, "🐰🧸❤️✨👦"),
    ("Five Children and It", "E. Nesbit", 1902, "👧👦👧👦👶🏖️✨"),
    ("The Railway Children", "E. Nesbit", 1906, "👧👦👧🚂🚩"),
    ("Sleeping Beauty and Other Fairy Tales", "Charles Perrault", 1697, "👸😴🌹🧙‍♀️🏰"),
    ("The Sorrows of Young Werther", "Johann Wolfgang von Goethe", 1774, "💌💔🌸🧥😢"),
]
PER_DAY = 5
FIRST_DAY = date(2026, 12, 1)


def day_number(today=None):
    return ((today or date.today()) - FIRST_DAY).days + 1


def day_books(n):
    """The five books of day n: every book once before any comes back, in a new order each round"""
    per_round = len(BOOKS) // PER_DAY
    rnd, slot = divmod(n - 1, per_round)
    order = list(range(len(BOOKS)))
    random.Random(f"emoji-round-{rnd}").shuffle(order)
    return order[slot * PER_DAY:(slot + 1) * PER_DAY]


def choices(index, n):
    """Six titles to pick from: the right one and five others, always the same for the same day"""
    rng = random.Random(f"emoji-{n}-{index}")
    others = rng.sample([i for i in range(len(BOOKS)) if i != index], 5)
    options = others + [index]
    rng.shuffle(options)
    return [BOOKS[i][0] for i in options]


@puzzles.route("/daily")
def daily():
    count("emoji")
    return render_template("emoji.html", today=day_number())


@puzzles.route("/api/emoji/day")
def api_day():
    today = day_number()
    n = request.args.get("n", today, type=int)
    if n < 1 or n > today:
        return jsonify({"error": "that day hasn't come yet"}), 400
    return jsonify({"number": n, "today": today,
                    "puzzles": [{"emojis": BOOKS[i][3], "options": choices(i, n)} for i in day_books(n)]})


@puzzles.route("/api/emoji/guess", methods=["POST"])
def api_guess():
    """Is it right? A miss gives the next clue; the third miss (or a right answer) shows the book"""
    data = request.get_json(silent=True) or {}
    try:
        n, card, tries = int(data["n"]), int(data["card"]), int(data.get("tries", 0))
        index = day_books(n)[card]
    except (KeyError, ValueError, TypeError, IndexError):
        return jsonify({"error": "bad guess"}), 400
    title, author, year, emojis = BOOKS[index]
    right = data.get("title") == title
    if not right and tries < 2:
        when = f"{-year} BC" if year < 0 else (f"around the year {year}" if year < 1000 else str(year))
        clue = f"first told {when}" if year < 1500 else f"first published in {when}"
        return jsonify({"right": False, "clue": clue if tries == 0 else f"by {author}"})
    found = search_book(title, author)
    return jsonify({"right": right, "points": (3 - tries) if right else 0, "title": title, "author": author, "year": year,
                    "work_id": found["id"] if found else None, "cover": found["cover"] if found else None})
