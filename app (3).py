# Parts of this file written with help from Claude.
import csv
import math
import hmac
import json
import os
import random
import re
import secrets
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for, Response, send_from_directory
import requests

from gutenberg import chapters, find_free_book, load_pages
from moods import MOODS, detect_mood, get_films, hex_to_rgb
from palette import get_palette
from research import GENRES, features as cover_features

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NOTES_DB = os.path.join(BASE_DIR, "notes.db")
CACHE_FILE = os.path.join(BASE_DIR, "cache.json")

# The secret key for the admin page: set it with   export ADMIN_KEY=your-secret-word
ADMIN_KEY = os.environ.get("ADMIN_KEY", "")

# A note disappears after this many readers report it
REPORTS_TO_HIDE = 3

# Words that are not allowed on the margins (add more if you need)
BAD_WORDS = re.compile(
    r"(fuck|shit|bitch|cunt|pussy|whore|slut|nigg|fag|retard|"
    r"хуй|хуе|хуё|пизд|ебат|ебан|ёбан|бляд|блят|сука|суки|мудак|гандон|пидор|пидар|шлюх|долбо)",
    re.IGNORECASE
)

# Books for the "tonight's picks" shelf on the home page: (title, author)
# The first day of the daily drawer (and of the nightly picks)
DAILY_START = datetime(2026, 11, 24, tzinfo=timezone.utc).date()

# Tonight's picks: eight books from this list, a different set every night,
# the same for everyone (like the daily drawer). All of them are classics.
PICKS_POOL = [
    # love and society
    ("Little Women", "Louisa May Alcott"), ("Pride and Prejudice", "Jane Austen"), ("Emma", "Jane Austen"),
    ("Persuasion", "Jane Austen"), ("Sense and Sensibility", "Jane Austen"), ("Northanger Abbey", "Jane Austen"),
    ("Mansfield Park", "Jane Austen"), ("Jane Eyre", "Charlotte Brontë"), ("Villette", "Charlotte Brontë"),
    ("Wuthering Heights", "Emily Brontë"), ("Agnes Grey", "Anne Brontë"), ("The Tenant of Wildfell Hall", "Anne Brontë"),
    ("North and South", "Elizabeth Gaskell"), ("Cranford", "Elizabeth Gaskell"), ("Middlemarch", "George Eliot"),
    ("Silas Marner", "George Eliot"), ("The Mill on the Floss", "George Eliot"), ("Anna Karenina", "Leo Tolstoy"),
    ("Madame Bovary", "Gustave Flaubert"), ("The Age of Innocence", "Edith Wharton"), ("The House of Mirth", "Edith Wharton"),
    ("Ethan Frome", "Edith Wharton"), ("A Room with a View", "E. M. Forster"), ("Howards End", "E. M. Forster"),
    ("The Portrait of a Lady", "Henry James"), ("Washington Square", "Henry James"), ("Daisy Miller", "Henry James"),
    ("Tess of the d'Urbervilles", "Thomas Hardy"), ("Far from the Madding Crowd", "Thomas Hardy"),
    ("Jude the Obscure", "Thomas Hardy"), ("The Mayor of Casterbridge", "Thomas Hardy"), ("Vanity Fair", "William Makepeace Thackeray"),
    ("The Awakening", "Kate Chopin"), ("O Pioneers!", "Willa Cather"), ("My Ántonia", "Willa Cather"),
    ("The Great Gatsby", "F. Scott Fitzgerald"), ("This Side of Paradise", "F. Scott Fitzgerald"),
    ("Romeo and Juliet", "William Shakespeare"), ("A Midsummer Night's Dream", "William Shakespeare"),
    ("Much Ado About Nothing", "William Shakespeare"), ("The Importance of Being Earnest", "Oscar Wilde"),
    ("Cyrano de Bergerac", "Edmond Rostand"), ("The Sorrows of Young Werther", "Johann Wolfgang von Goethe"),
    ("Eugene Onegin", "Alexander Pushkin"), ("The Lady with the Dog", "Anton Chekhov"),
    # childhood and wonder
    ("The Little Prince", "Antoine de Saint-Exupéry"), ("Alice's Adventures in Wonderland", "Lewis Carroll"),
    ("Through the Looking-Glass", "Lewis Carroll"), ("Peter Pan", "J. M. Barrie"), ("The Secret Garden", "Frances Hodgson Burnett"),
    ("A Little Princess", "Frances Hodgson Burnett"), ("Little Lord Fauntleroy", "Frances Hodgson Burnett"),
    ("Anne of Green Gables", "L. M. Montgomery"), ("Anne of Avonlea", "L. M. Montgomery"), ("Emily of New Moon", "L. M. Montgomery"),
    ("The Wonderful Wizard of Oz", "L. Frank Baum"), ("The Wind in the Willows", "Kenneth Grahame"), ("Black Beauty", "Anna Sewell"),
    ("Heidi", "Johanna Spyri"), ("Pollyanna", "Eleanor H. Porter"), ("Rebecca of Sunnybrook Farm", "Kate Douglas Wiggin"),
    ("The Jungle Book", "Rudyard Kipling"), ("Just So Stories", "Rudyard Kipling"), ("Kim", "Rudyard Kipling"),
    ("The Velveteen Rabbit", "Margery Williams"), ("The Railway Children", "E. Nesbit"), ("Five Children and It", "E. Nesbit"),
    ("Pinocchio", "Carlo Collodi"), ("The Happy Prince and Other Tales", "Oscar Wilde"), ("Grimms' Fairy Tales", "Jacob Grimm"),
    ("Fairy Tales", "Hans Christian Andersen"), ("The Princess and the Goblin", "George MacDonald"), ("Little Men", "Louisa May Alcott"),
    ("Eight Cousins", "Louisa May Alcott"), ("Daddy-Long-Legs", "Jean Webster"), ("The Story of Doctor Dolittle", "Hugh Lofting"),
    ("Winnie-the-Pooh", "A. A. Milne"), ("Bambi", "Felix Salten"),
    # adventure and the sea
    ("Treasure Island", "Robert Louis Stevenson"), ("Kidnapped", "Robert Louis Stevenson"), ("Robinson Crusoe", "Daniel Defoe"),
    ("Gulliver's Travels", "Jonathan Swift"), ("Moby Dick", "Herman Melville"), ("The Count of Monte Cristo", "Alexandre Dumas"),
    ("The Three Musketeers", "Alexandre Dumas"), ("The Man in the Iron Mask", "Alexandre Dumas"), ("Ivanhoe", "Walter Scott"),
    ("The Last of the Mohicans", "James Fenimore Cooper"), ("The Call of the Wild", "Jack London"), ("White Fang", "Jack London"),
    ("The Sea-Wolf", "Jack London"), ("Around the World in Eighty Days", "Jules Verne"),
    ("Twenty Thousand Leagues Under the Sea", "Jules Verne"), ("Journey to the Center of the Earth", "Jules Verne"),
    ("The Mysterious Island", "Jules Verne"), ("From the Earth to the Moon", "Jules Verne"), ("King Solomon's Mines", "H. Rider Haggard"),
    ("She", "H. Rider Haggard"), ("The Prisoner of Zenda", "Anthony Hope"), ("The Scarlet Pimpernel", "Baroness Orczy"),
    ("Captain Blood", "Rafael Sabatini"), ("Scaramouche", "Rafael Sabatini"), ("The Swiss Family Robinson", "Johann David Wyss"),
    ("The Adventures of Tom Sawyer", "Mark Twain"), ("Adventures of Huckleberry Finn", "Mark Twain"),
    ("The Prince and the Pauper", "Mark Twain"), ("A Connecticut Yankee in King Arthur's Court", "Mark Twain"),
    ("Captains Courageous", "Rudyard Kipling"), ("The Lost World", "Arthur Conan Doyle"), ("Tarzan of the Apes", "Edgar Rice Burroughs"),
    ("A Princess of Mars", "Edgar Rice Burroughs"), ("The Thirty-Nine Steps", "John Buchan"), ("Beau Geste", "P. C. Wren"),
    # mystery and the dark
    ("The Adventures of Sherlock Holmes", "Arthur Conan Doyle"), ("A Study in Scarlet", "Arthur Conan Doyle"),
    ("The Sign of the Four", "Arthur Conan Doyle"), ("The Memoirs of Sherlock Holmes", "Arthur Conan Doyle"),
    ("The Moonstone", "Wilkie Collins"), ("The Woman in White", "Wilkie Collins"), ("The Mysterious Affair at Styles", "Agatha Christie"),
    ("The Secret Adversary", "Agatha Christie"), ("The Innocence of Father Brown", "G. K. Chesterton"),
    ("The Man Who Was Thursday", "G. K. Chesterton"), ("Dracula", "Bram Stoker"), ("The Phantom of the Opera", "Gaston Leroux"),
    ("The Mystery of the Yellow Room", "Gaston Leroux"), ("The Legend of Sleepy Hollow", "Washington Irving"),
    ("The Fall of the House of Usher", "Edgar Allan Poe"), ("The Murders in the Rue Morgue", "Edgar Allan Poe"),
    ("The Invisible Man", "H. G. Wells"), ("The Island of Doctor Moreau", "H. G. Wells"), ("The Castle of Otranto", "Horace Walpole"),
    ("The Mysteries of Udolpho", "Ann Radcliffe"), ("Uncle Silas", "Joseph Sheridan Le Fanu"), ("The Beetle", "Richard Marsh"),
    ("The King in Yellow", "Robert W. Chambers"), ("The Monkey's Paw", "W. W. Jacobs"),
    ("The Riddle of the Sands", "Erskine Childers"), ("Trent's Last Case", "E. C. Bentley"),
    # ideas and the future
    ("The Time Machine", "H. G. Wells"), ("The War of the Worlds", "H. G. Wells"), ("The First Men in the Moon", "H. G. Wells"),
    ("Frankenstein", "Mary Shelley"), ("The Last Man", "Mary Shelley"), ("Herland", "Charlotte Perkins Gilman"),
    ("The Yellow Wallpaper", "Charlotte Perkins Gilman"), ("Flatland", "Edwin A. Abbott"), ("Looking Backward", "Edward Bellamy"),
    ("R.U.R.", "Karel Čapek"), ("We", "Yevgeny Zamyatin"), ("Erewhon", "Samuel Butler"), ("Utopia", "Thomas More"),
    ("Candide", "Voltaire"), ("Siddhartha", "Hermann Hesse"), ("Demian", "Hermann Hesse"), ("The Metamorphosis", "Franz Kafka"),
    ("The Trial", "Franz Kafka"), ("Notes from Underground", "Fyodor Dostoevsky"), ("The Prophet", "Kahlil Gibran"),
    ("Walden", "Henry David Thoreau"), ("Meditations", "Marcus Aurelius"), ("The Art of War", "Sun Tzu"),
    # big novels for long nights
    ("War and Peace", "Leo Tolstoy"), ("Crime and Punishment", "Fyodor Dostoevsky"), ("The Brothers Karamazov", "Fyodor Dostoevsky"),
    ("The Idiot", "Fyodor Dostoevsky"), ("Dead Souls", "Nikolai Gogol"), ("Fathers and Sons", "Ivan Turgenev"),
    ("A Hero of Our Time", "Mikhail Lermontov"), ("Les Misérables", "Victor Hugo"), ("The Hunchback of Notre-Dame", "Victor Hugo"),
    ("Don Quixote", "Miguel de Cervantes"), ("The Red and the Black", "Stendhal"), ("Father Goriot", "Honoré de Balzac"),
    ("Germinal", "Émile Zola"), ("Great Expectations", "Charles Dickens"), ("A Tale of Two Cities", "Charles Dickens"),
    ("Oliver Twist", "Charles Dickens"), ("David Copperfield", "Charles Dickens"), ("Bleak House", "Charles Dickens"),
    ("A Christmas Carol", "Charles Dickens"), ("Hard Times", "Charles Dickens"), ("The Scarlet Letter", "Nathaniel Hawthorne"),
    ("The House of the Seven Gables", "Nathaniel Hawthorne"), ("Uncle Tom's Cabin", "Harriet Beecher Stowe"),
    ("The Red Badge of Courage", "Stephen Crane"), ("Heart of Darkness", "Joseph Conrad"), ("Lord Jim", "Joseph Conrad"),
    ("Sons and Lovers", "D. H. Lawrence"), ("Main Street", "Sinclair Lewis"), ("Babbitt", "Sinclair Lewis"),
    ("The Jungle", "Upton Sinclair"), ("Of Human Bondage", "W. Somerset Maugham"), ("The Moon and Sixpence", "W. Somerset Maugham"),
    ("Mrs Dalloway", "Virginia Woolf"), ("Jacob's Room", "Virginia Woolf"), ("Ulysses", "James Joyce"),
    ("Dubliners", "James Joyce"), ("A Portrait of the Artist as a Young Man", "James Joyce"), ("The Odyssey", "Homer"),
    ("The Iliad", "Homer"), ("The Divine Comedy", "Dante Alighieri"), ("Paradise Lost", "John Milton"),
    ("The Canterbury Tales", "Geoffrey Chaucer"), ("Beowulf", "Anonymous"), ("One Thousand and One Nights", "Anonymous"),
    ("Leaves of Grass", "Walt Whitman"), ("Poems", "Emily Dickinson"), ("The Raven and Other Poems", "Edgar Allan Poe"),
]
PICKS_PER_NIGHT = 8


def tonights_picks(day=None):
    """The eight books of one night: changes at midnight (UTC), same for every reader.

    The whole list is shuffled once and then read eight books at a time, night after
    night, so no book comes back until every other one has had its night. After a full
    round the list is shuffled again in a new order.
    """
    day = day or datetime.now(timezone.utc).date()
    nights_per_round = len(PICKS_POOL) // PICKS_PER_NIGHT
    night = (day - DAILY_START).days
    round_number, place = divmod(night, nights_per_round)
    order = PICKS_POOL[:]
    random.Random("picks-round-" + str(round_number)).shuffle(order)
    return order[place * PICKS_PER_NIGHT:(place + 1) * PICKS_PER_NIGHT]


# The secret shelf: it only appears after midnight
# The winter shelf: from December 1 to January 10 the library gets ready for the New Year.
# All of these are free to read here (public domain).
WINTER_BOOKS = [
    ("A Christmas Carol", "Charles Dickens"),
    ("The Nutcracker and the Mouse King", "E. T. A. Hoffmann"),
    ("The Snow Queen", "Hans Christian Andersen"),
    ("The Gift of the Magi", "O. Henry"),
    ("Little Women", "Louisa May Alcott"),
    ("The Night Before Christmas", "Clement Clarke Moore"),
    ("The Chimes", "Charles Dickens"),
    ("The Little Match Girl", "Hans Christian Andersen"),
]


def is_winter(day=None):
    """December 1 to January 10: the New Year season"""
    day = day or datetime.now(timezone.utc).date()
    return (day.month == 12) or (day.month == 1 and day.day <= 10)


NIGHT_BOOKS = [
    ("Frankenstein", "Mary Shelley"),
    ("Carmilla", "Joseph Sheridan Le Fanu"),
    ("The Strange Case of Dr. Jekyll and Mr. Hyde", "Robert Louis Stevenson"),
    ("The Turn of the Screw", "Henry James"),
    ("The Picture of Dorian Gray", "Oscar Wilde"),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle"),
]

# Blind dates with a book: (title, author, three hints). All of them are free to read.
BLIND_DATES = [
    ("Pride and Prejudice", "Jane Austen", ["ballrooms", "first impressions", "a slow burn"]),
    ("Jane Eyre", "Charlotte Brontë", ["an orphan", "a locked attic", "a fierce heart"]),
    ("Frankenstein", "Mary Shelley", ["lightning", "loneliness", "who is the monster?"]),
    ("The Secret Garden", "Frances Hodgson Burnett", ["a hidden door", "roses", "healing"]),
    ("Little Women", "Louisa May Alcott", ["four sisters", "winter", "growing up"]),
    ("Alice's Adventures in Wonderland", "Lewis Carroll", ["a rabbit hole", "a tea party", "nonsense"]),
    ("Anne of Green Gables", "L. M. Montgomery", ["red braids", "big words", "a new home"]),
    ("The Picture of Dorian Gray", "Oscar Wilde", ["a portrait", "beauty", "a secret sin"]),
    ("Treasure Island", "Robert Louis Stevenson", ["a map", "pirates", "the sea"]),
    ("Peter Pan", "J. M. Barrie", ["an open window", "flying", "never growing up"]),
    ("The Wonderful Wizard of Oz", "L. Frank Baum", ["a storm", "silver shoes", "going home"]),
    ("The Adventures of Sherlock Holmes", "Arthur Conan Doyle", ["fog", "clues", "a violin"]),
    ("Gitanjali", "Rabindranath Tagore", ["songs", "prayer", "the infinite"]),
    ("The Prophet", "Kahlil Gibran", ["a ship", "a farewell", "wisdom"]),
]

# Things we already found are remembered, so pages open faster.
# Books are also saved to cache.json, so the site remembers them even after a restart.
readable_cache = {}
last_note_time = {}
cache_lock = threading.RLock()


def load_cache():
    """Read the books we remembered last time"""
    try:
        with open(CACHE_FILE) as file:
            saved = json.load(file)
        return saved.get("search", {}), saved.get("books", {})
    except (OSError, ValueError):
        return {}, {}


def save_cache():
    """Write the remembered books to cache.json"""
    with cache_lock:
        data = json.dumps({"search": search_cache, "books": book_cache})
        temporary = CACHE_FILE + ".tmp"
        with open(temporary, "w") as file:
            file.write(data)
        os.replace(temporary, CACHE_FILE)


search_cache, book_cache = load_cache()


def clean_description(text):
    """Remove Open Library's extra notes and links from a description"""
    text = re.split(r"\s*(?:\\?-{2,}|\(\[source\]|Also contained in)", text)[0]
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)      # **bold** from Markdown
    text = text.replace("**", "")
    return text.strip() or "No description yet."


def search_book(title, author):
    """Find one book on Open Library by title and author (remembered after the first time)"""
    key = title + "|" + author
    if key in search_cache:
        return search_cache[key]

    try:
        response = requests.get(
            "https://openlibrary.org/search.json",
            params={"title": title, "author": author, "limit": 1, "fields": "key,title,cover_i"},
            timeout=10
        )
        response.raise_for_status()
        doc = response.json()["docs"][0]
    except (requests.RequestException, IndexError, KeyError, ValueError):
        return None

    if not doc.get("cover_i"):
        return None

    found = {
        "id": doc["key"].split("/")[-1],
        "title": title,
        "author": author,
        "cover": f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-M.jpg"
    }
    with cache_lock:
        search_cache[key] = found
        save_cache()
    return found


def get_shelf(books):
    """A list of (title, author) -> a list of books with covers.
    All the books are asked for at the same time, not one by one, so the page opens fast."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        found = list(pool.map(lambda book: search_book(*book), books))
    return [book for book in found if book]


def get_book(work_id):
    """Everything about one book: description, cover, palette and mood"""
    if work_id in book_cache:
        return book_cache[work_id]

    response = requests.get(
        f"https://openlibrary.org/works/{work_id}.json",
        timeout=15
    )
    response.raise_for_status()
    work = response.json()

    description = work.get("description", "No description yet.")
    if isinstance(description, dict):
        description = description.get("value", "")

    covers = [c for c in work.get("covers", []) if c and c > 0]
    cover = f"https://covers.openlibrary.org/b/id/{covers[0]}-L.jpg" if covers else None

    palette = []
    if cover:
        try:
            palette = get_palette(cover)
        except Exception:
            palette = []

    mood_key = detect_mood(palette) if palette else None

    info = {
        "id": work_id,
        "title": work.get("title", "Untitled"),
        "description": clean_description(description),
        "cover": cover,
        "palette": palette,
        "mood_key": mood_key,
    }
    with cache_lock:
        book_cache[work_id] = info
        save_cache()
    return info


def find_readable(work_id):
    """A free copy of this book on Project Gutenberg, or None"""
    if work_id in readable_cache:
        return readable_cache[work_id]

    info = get_book(work_id)
    found = find_free_book(info["title"], work_author(work_id))
    readable_cache[work_id] = found
    return found


other_ways_cache = {}


@app.route("/api/other-ways/<work_id>")
def other_ways(work_id):
    """Legal ways to read a book that isn't free yet: borrow it from Open Library's lending library,
    or read the free sample pages Google Books shows. Only what really exists for this book."""
    if not re.fullmatch(r"OL\d+W", work_id):
        return jsonify({"error": "not a book"}), 400
    if work_id not in other_ways_cache:
        ways = {"borrow": None, "sample": None}
        try:
            found = requests.get("https://openlibrary.org/search.json", timeout=10, params={
                "q": f"key:/works/{work_id}", "fields": "key,ebook_access", "limit": 1}).json().get("docs", [])
            if found and found[0].get("ebook_access") in ("borrowable", "public"):
                ways["borrow"] = f"https://openlibrary.org/works/{work_id}"
        except (requests.RequestException, ValueError):
            pass
        try:
            info = get_book(work_id)
            author = work_author(work_id) or ""
            query = f'intitle:"{info["title"]}"' + (f' inauthor:"{author}"' if author else "")
            items = requests.get("https://www.googleapis.com/books/v1/volumes", timeout=10, params={
                "q": query, "maxResults": 10, "printType": "books"}).json().get("items", [])
            for item in items:
                access = item.get("accessInfo", {})
                if access.get("embeddable") and access.get("viewability") in ("PARTIAL", "ALL_PAGES"):
                    ways["sample"] = item.get("id")
                    break
        except (requests.RequestException, ValueError, KeyError):
            pass
        other_ways_cache[work_id] = ways
    return jsonify(other_ways_cache[work_id])


@app.route("/sample/<work_id>/<volume>")
def sample(work_id, volume):
    """The free sample pages of a new book, from Google Books, inside the library"""
    if not re.fullmatch(r"OL\d+W", work_id) or not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", volume):
        abort(404)
    try:
        title = get_book(work_id)["title"]
    except requests.RequestException:
        title = "A book"
    count("sample")
    return render_template("sample.html", title=title, work_id=work_id, volume=volume)


def work_author(work_id):
    """The name of the first author of a book on Open Library, or None"""
    work = requests.get(f"https://openlibrary.org/works/{work_id}.json", timeout=15).json()
    for entry in work.get("authors", []):
        key = (entry.get("author") or {}).get("key")
        if key:
            return requests.get(f"https://openlibrary.org{key}.json", timeout=15).json().get("name")
    return None


def notes_db():
    """Open the database of margin notes and visits (and create it the first time)"""
    db = sqlite3.connect(NOTES_DB)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_id TEXT NOT NULL,
            paragraph INTEGER NOT NULL,
            text TEXT NOT NULL,
            place TEXT,
            created TEXT NOT NULL,
            reports INTEGER NOT NULL DEFAULT 0
        )
    """)
    # notes made before reports existed get the new column
    columns = [row["name"] for row in db.execute("PRAGMA table_info(notes)")]
    if "reports" not in columns:
        db.execute("ALTER TABLE notes ADD COLUMN reports INTEGER NOT NULL DEFAULT 0")
    db.execute("CREATE INDEX IF NOT EXISTS notes_by_book ON notes (work_id, paragraph)")

    # anonymous events for the counter: who = a random id from a cookie, never a name or an address
    db.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            visitor TEXT NOT NULL,
            kind TEXT NOT NULL
        )
    """)
    db.execute("CREATE INDEX IF NOT EXISTS events_by_day ON events (day, kind)")
    # reading together: a small group reads one book and sees each other's page
    db.execute("""
        CREATE TABLE IF NOT EXISTS together (
            code TEXT NOT NULL, work_id TEXT NOT NULL, visitor TEXT NOT NULL,
            name TEXT, page INTEGER NOT NULL DEFAULT 1, total INTEGER, updated TEXT NOT NULL,
            PRIMARY KEY (code, visitor)
        )
    """)
    # book clubs: a class or a library group reads one book; the leader sees progress without names
    db.execute("""
        CREATE TABLE IF NOT EXISTS clubs (
            code TEXT PRIMARY KEY, work_id TEXT NOT NULL, title TEXT NOT NULL,
            name TEXT NOT NULL, created TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS club_members (
            code TEXT NOT NULL, visitor TEXT NOT NULL, page INTEGER NOT NULL, total INTEGER,
            updated TEXT NOT NULL, PRIMARY KEY (code, visitor)
        )
    """)
    # how a book made readers feel: one feeling per reader per book
    db.execute("""
        CREATE TABLE IF NOT EXISTS feelings (
            work_id TEXT NOT NULL, visitor TEXT NOT NULL, feeling TEXT NOT NULL,
            PRIMARY KEY (work_id, visitor)
        )
    """)
    # books given as gifts, with a dedication on the first page
    db.execute("""
        CREATE TABLE IF NOT EXISTS gifts (
            code TEXT PRIMARY KEY, work_id TEXT NOT NULL, title TEXT NOT NULL,
            dedication TEXT NOT NULL, sender TEXT, created TEXT NOT NULL
        )
    """)
    # the little free library: a slip recommending a book, left for a stranger
    db.execute("""
        CREATE TABLE IF NOT EXISTS slips (
            id INTEGER PRIMARY KEY AUTOINCREMENT, visitor TEXT NOT NULL, title TEXT NOT NULL,
            why TEXT NOT NULL, created TEXT NOT NULL, reports INTEGER NOT NULL DEFAULT 0
        )
    """)
    # letters that readers leave on the last page, for the next person who finishes the book
    db.execute("""
        CREATE TABLE IF NOT EXISTS letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_id TEXT NOT NULL,
            visitor TEXT NOT NULL,
            text TEXT NOT NULL,
            place TEXT,
            created TEXT NOT NULL,
            reports INTEGER NOT NULL DEFAULT 0
        )
    """)

    # answers from the "beat the computer" game on the research page
    db.execute("""
        CREATE TABLE IF NOT EXISTS guesses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            visitor TEXT NOT NULL,
            cover_id TEXT NOT NULL,
            genre TEXT NOT NULL,
            guess TEXT NOT NULL,
            correct INTEGER NOT NULL,
            computer_correct INTEGER NOT NULL
        )
    """)
    return db


# who was in the library recently: reader id -> time of their last step (kept in memory only)
last_seen = {}


def readers_now(minutes=30):
    """How many different readers were here in the last half hour"""
    edge = time.time() - minutes * 60
    for visitor in [v for v, t in last_seen.items() if t < edge]:
        del last_seen[visitor]
    return len(last_seen)


def count(kind):
    """Remember that something happened: a visit, a page read, an unwrapped blind date..."""
    visitor = request.cookies.get("reader") or getattr(request, "new_reader", "")
    if visitor:
        last_seen[visitor] = time.time()
    db = notes_db()
    db.execute(
        "INSERT INTO events (day, visitor, kind) VALUES (?, ?, ?)",
        (datetime.now(timezone.utc).date().isoformat(), visitor, kind)
    )
    db.commit()
    db.close()


@app.before_request
def give_reader_id():
    """Every new reader gets a random anonymous id, so we can count readers without knowing who they are"""
    if not request.cookies.get("reader"):
        request.new_reader = secrets.token_hex(8)


@app.after_request
def save_reader_id(response):
    new_reader = getattr(request, "new_reader", None)
    if new_reader:
        response.set_cookie("reader", new_reader, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response


def is_admin(key):
    return bool(ADMIN_KEY) and hmac.compare_digest(key or "", ADMIN_KEY)


def warm_up():
    """When the site starts, quietly prepare the home page books and their colors"""
    shelf = get_shelf(tonights_picks() + NIGHT_BOOKS + (WINTER_BOOKS if is_winter() else []))
    for book in shelf:
        try:
            get_book(book["id"])
        except requests.RequestException:
            pass


threading.Thread(target=warm_up, daemon=True).start()


@app.route("/sw.js")
def service_worker():
    """The service worker has to live at the root so it can look after every page"""
    response = send_from_directory(os.path.join(BASE_DIR, "static"), "sw.js", mimetype="application/javascript")
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.route("/offline")
def offline():
    return render_template("offline.html")


@app.route("/wrapped")
def wrapped():
    """Shelf Wrapped: everything is counted in the reader's own browser, nothing is sent here"""
    count("wrapped")
    return render_template("wrapped.html", year=datetime.now(timezone.utc).year)


@app.errorhandler(500)
def server_error(error):
    return render_template("message.html", title="The library tripped over a shelf",
                           text="Something broke on our side. Try again in a minute, or go back to the front desk."), 500


@app.errorhandler(404)
def not_found(error):
    return render_template("not_found.html"), 404


@app.route("/")
def index():
    count("visit")
    return render_template(
        "index.html",
        books=get_shelf(tonights_picks()),
        night_books=get_shelf(NIGHT_BOOKS),
        tonight=tonight_in_the_library(),
        # ?season=winter shows the New Year look on any day (for testing)
        winter_books=get_shelf(WINTER_BOOKS) if is_winter() or request.args.get("season") == "winter" else []
    )


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()

    if not q:
        return index()

    try:
        response = requests.get(
            "https://openlibrary.org/search.json",
            # "q" looks at titles and authors, so "austen" finds Jane Austen's books too
            params={"q": q, "limit": 20, "fields": "key,title,author_name,first_publish_year,cover_i"},
            timeout=20
        )
        response.raise_for_status()
        docs = response.json().get("docs", [])
    except requests.RequestException:
        return render_template("results.html", books=[], query=q, error=True)

    books = []

    for doc in docs:
        if not doc.get("cover_i"):
            continue

        books.append({
            "id": doc["key"].split("/")[-1],
            "title": doc.get("title", "Untitled"),
            "author": ", ".join(doc.get("author_name", ["Unknown author"])),
            "year": doc.get("first_publish_year"),
            "cover": f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-M.jpg"
        })

    return render_template("results.html", books=books, query=q, error=False)


@app.route("/book/<work_id>")
def book(work_id):
    try:
        info = get_book(work_id)
    except requests.RequestException:
        return render_template("message.html", title="The book got lost in the dark",
                               text="Open Library didn't answer. Please try again in a moment.")

    count("book")
    mood = MOODS[info["mood_key"]] if info["mood_key"] else None
    films = get_films(info["mood_key"]) if info["mood_key"] else []

    return render_template(
        "book.html",
        title=info["title"],
        description=clean_description(info["description"]),
        cover=info["cover"],
        palette=info["palette"],
        mood=mood,
        films=films,
        twins=same_colors(info["palette"], info["title"]),
        work_id=work_id
    )


@app.route("/read/<work_id>")
def read(work_id):
    """A cozy reading page for free public-domain books"""
    try:
        info = get_book(work_id)
        free = find_readable(work_id)
    except requests.RequestException:
        return render_template("message.html", title="The book got lost in the dark",
                               text="We couldn't open this book. Please try again in a moment.")

    if not free:
        return render_template("read.html", info=info, free=None, work_id=work_id)

    try:
        pages = load_pages(free)
    except requests.RequestException:
        return render_template("message.html", title="The pages got lost in the dark",
                               text="We couldn't load the text of this book. Please try again in a moment.")

    page = request.args.get("page", 1, type=int)
    # ?p=123 opens the page that holds paragraph 123 (a link to a note on the margin)
    wanted = request.args.get("p", type=int)
    if wanted is not None:
        seen = 0
        for number, one in enumerate(pages, start=1):
            if seen + len(one) > wanted:
                page = number
                break
            seen += len(one)
    page = max(1, min(page, len(pages)))
    count("read")

    # Every paragraph of the book has its own number, so notes stay in the right place
    offset = sum(len(p) for p in pages[:page - 1])

    return render_template(
        "read.html",
        info=info,
        free=free,
        paragraphs=pages[page - 1],
        offset=offset,
        page=page,
        total=len(pages),
        contents=chapters(pages),
        words_left=sum(len(p["text"].split()) for rest in pages[page - 1:] for p in rest),
        work_id=work_id,
        has_page="page" in request.args or "p" in request.args,
        focus=wanted
    )


@app.route("/blind")
def blind():
    """A blind date with a book: three hints, a melody, and a wrapped cover"""
    skip = request.args.get("skip", "")
    choices = [date for date in BLIND_DATES if date[0] != skip]
    random.shuffle(choices)

    for title, author, hints in choices[:4]:
        found = search_book(title, author)
        if not found:
            continue
        try:
            info = get_book(found["id"])
        except requests.RequestException:
            continue
        mood = MOODS[info["mood_key"]] if info["mood_key"] else None
        count("blind")
        return render_template("blind.html", book=found, info=info, hints=hints, mood=mood)

    return render_template("message.html", title="All the dates are asleep",
                           text="We couldn't wrap a book right now. Please try again in a moment.")


@app.route("/shelf")
def shelf():
    count("shelf")
    return render_template("shelf.html")


# ---------- "Beat the computer": people guess a genre from cover colors ----------

GAME = {}


def game_data():
    """Load the research covers once, and prepare the computer's 'judge'"""
    if "rows" in GAME:
        return GAME
    rows, seen = [], set()
    try:
        with open(os.path.join(BASE_DIR, "research_covers.csv"), newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["cover_id"] not in seen:
                    seen.add(row["cover_id"])
                    rows.append(row)
    except OSError:
        pass
    GAME["rows"] = rows
    GAME["by_id"] = {row["cover_id"]: row for row in rows}
    if rows:
        X = [cover_features(row) for row in rows]
        n = len(X[0])
        mean = [sum(x[i] for x in X) / len(X) for i in range(n)]
        std = [max(1e-9, (sum((x[i] - mean[i]) ** 2 for x in X) / len(X)) ** 0.5) for i in range(n)]
        GAME["z"] = {row["cover_id"]: [(x[i] - mean[i]) / std[i] for i in range(n)] for row, x in zip(rows, X)}
        GAME["sums"], GAME["counts"] = {}, {}
        for row in rows:
            g, z = row["genre"], GAME["z"][row["cover_id"]]
            GAME["sums"][g] = [a + b for a, b in zip(GAME["sums"].get(g, [0] * n), z)]
            GAME["counts"][g] = GAME["counts"].get(g, 0) + 1
    return GAME


def computer_guess(cover_id):
    """The same nearest-centroid judge as research.py. It never learns from the cover it is guessing."""
    g = game_data()
    z = g["z"][cover_id]
    own = g["by_id"][cover_id]["genre"]
    best, best_distance = None, None
    for genre, total in g["sums"].items():
        n = g["counts"][genre]
        if genre == own:
            if n < 2:
                continue
            center = [(a - b) / (n - 1) for a, b in zip(total, z)]
        else:
            center = [a / n for a in total]
        distance = sum((a - b) ** 2 for a, b in zip(z, center))
        if best_distance is None or distance < best_distance:
            best, best_distance = genre, distance
    return best


def guess_stats():
    db = notes_db()
    row = db.execute("SELECT COUNT(*) AS n, SUM(correct) AS h, SUM(computer_correct) AS c, COUNT(DISTINCT visitor) AS p FROM guesses").fetchone()
    db.close()
    n = row["n"] or 0
    return {
        "total": n,
        "players": row["p"] or 0,
        "human_pct": round(100 * (row["h"] or 0) / n) if n else None,
        "computer_pct": round(100 * (row["c"] or 0) / n) if n else None,
    }


@app.route("/api/guess/next")
def guess_next():
    rows = game_data()["rows"]
    if not rows:
        return jsonify({"error": "no covers yet"}), 404
    row = random.choice(rows)
    return jsonify({"id": row["cover_id"], "palette": row["palette"].split(), "names": [color_name(c) for c in row["palette"].split()]})


def clue_text(row, n):
    """Clue 2: when the book was first published. Clue 3: the shape of its title."""
    if n == 2:
        year = row["year"]
        return f"first published in the {int(year) // 10 * 10}s" if year.isdigit() else "the year of publication is lost"
    words = row["title"].split()
    first = row["title"].strip()[:1].upper() or "?"
    return f"title: {len(words)} word{'s' if len(words) != 1 else ''}, begins with \u201c{first}\u201d"


@app.route("/api/guess", methods=["POST"])
def guess_answer():
    """One guess at one clue. Only first-clue guesses (colors alone) go into the research data."""
    data = request.get_json(silent=True) or {}
    cover_id, guess = str(data.get("id", "")), str(data.get("guess", ""))
    try:
        clue = min(3, max(1, int(data.get("clue", 1))))
    except (TypeError, ValueError):
        clue = 1
    row = game_data()["by_id"].get(cover_id)
    if not row or guess not in GENRES:
        return jsonify({"error": "bad guess"}), 400
    correct = guess == row["genre"]
    computer = computer_guess(cover_id)
    computer_correct = computer == row["genre"]
    if clue == 1:
        visitor = request.cookies.get("reader") or getattr(request, "new_reader", "")
        db = notes_db()
        db.execute(
            "INSERT INTO guesses (day, visitor, cover_id, genre, guess, correct, computer_correct) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).date().isoformat(), visitor, cover_id, row["genre"], guess, int(correct), int(computer_correct))
        )
        db.commit()
        db.close()
    if not correct and clue < 3:
        return jsonify({"correct": False, "next_clue": clue_text(row, clue + 1)})
    return jsonify({
        "correct": correct, "points": (4 - clue) if correct else 0,
        "genre": row["genre"], "genre_name": GENRES[row["genre"]], "title": row["title"], "year": row["year"],
        "computer": computer, "computer_name": GENRES.get(computer, "?"), "computer_correct": computer_correct,
        "stats": guess_stats(),
    })




@app.route("/api/daily")
def daily_books():
    """Five covers of the day: the same for everyone, like Wordle"""
    rows = sorted(game_data()["rows"], key=lambda row: row["cover_id"])
    if not rows:
        return jsonify({"error": "no covers yet"}), 404
    today = datetime.now(timezone.utc).date()
    today_number = (today - DAILY_START).days + 1
    # ?n=3 opens an old drawer from the archive; future drawers stay closed
    number = request.args.get("n", type=int)
    if not number or not 1 <= number <= today_number:
        number = today_number
    day = DAILY_START + timedelta(days=number - 1)
    picks = random.Random(day.isoformat()).sample(rows, min(5, len(rows)))
    return jsonify({
        "number": number,
        "today": today_number,
        "books": [{"id": row["cover_id"], "palette": row["palette"].split(), "names": [color_name(c) for c in row["palette"].split()]}
                  for row in picks],
    })


@app.route("/api/guess/stats")
def guess_stats_api():
    return jsonify(guess_stats())


# Only the first guess of each reader on each cover counts: a reader who meets
# the same cover again already knows the answer.
FIRST_GUESSES = """
    SELECT * FROM guesses WHERE id IN (SELECT MIN(id) FROM guesses GROUP BY visitor, cover_id)
"""


def wilson(hits, n, z=1.96):
    """95% confidence interval for a share (Wilson score), in percent"""
    if not n:
        return None, None
    p = hits / n
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    spread = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return round(100 * max(0, middle - spread)), round(100 * min(1, middle + spread))


def people_vs_machine():
    """Part 2 of the research: real readers against the color-only machine, by genre"""
    db = notes_db()
    rows = db.execute(f"SELECT genre, guess, correct, computer_correct, visitor FROM ({FIRST_GUESSES})").fetchall()
    db.close()
    total = len(rows)
    result = {"total": total, "players": len({r["visitor"] for r in rows}), "genres": [], "confusion": []}
    if not total:
        return result
    people = sum(r["correct"] for r in rows)
    machine = sum(r["computer_correct"] for r in rows)
    result.update({
        "people_pct": round(100 * people / total), "people_ci": wilson(people, total),
        "machine_pct": round(100 * machine / total), "machine_ci": wilson(machine, total),
        "chance_pct": round(100 / len(GENRES)),
    })
    for key, name in GENRES.items():
        g = [r for r in rows if r["genre"] == key]
        n = len(g)
        hits = sum(r["correct"] for r in g)
        bot = sum(r["computer_correct"] for r in g)
        wrong = {}
        for r in g:
            if not r["correct"]:
                wrong[r["guess"]] = wrong.get(r["guess"], 0) + 1
        mistaken = max(wrong, key=wrong.get) if wrong else None
        result["genres"].append({
            "name": name, "n": n,
            "people_pct": round(100 * hits / n) if n else None, "people_ci": wilson(hits, n),
            "machine_pct": round(100 * bot / n) if n else None,
            "mistaken_for": GENRES[mistaken] if mistaken else None,
        })
        # one row of the confusion table: what people answered when the cover was this genre
        result["confusion"].append({
            "name": name, "n": n,
            "cells": [round(100 * sum(1 for r in g if r["guess"] == other) / n) if n else 0 for other in GENRES],
        })
    result["names"] = list(GENRES.values())
    return result


def to_lab(hex_color):
    """A color as people see it (CIE Lab), so 'close' colors really look close"""
    def linear(v):
        v /= 255
        return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92
    r, g, b = (linear(c) for c in hex_to_rgb(hex_color))
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    x, y, z = f(x), f(y), f(z)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


# Names for colors, so people who don't see color differences (or can't see well) still know them
COLOR_NAMES = [
    ("#111111", "ink black"), ("#4a4a4a", "charcoal"), ("#9a9a9a", "fog grey"), ("#d9d9d9", "silver"),
    ("#ffffff", "white"), ("#f3ead8", "old paper"), ("#d9c8a0", "sand"), ("#a5764a", "leather brown"),
    ("#5a3a22", "dark brown"), ("#8a1f1f", "blood red"), ("#d33a2c", "bright red"), ("#c74b6b", "rose"),
    ("#e8b7c8", "blush pink"), ("#e07a3f", "sunset orange"), ("#f0a04b", "amber"), ("#d9b44a", "mustard"),
    ("#f2e27a", "lemon yellow"), ("#8fae7b", "sage green"), ("#2e5e3e", "forest green"), ("#6bbf8a", "mint"),
    ("#2f7a7a", "teal"), ("#4a7fb5", "sky blue"), ("#1f3a5f", "deep sea blue"), ("#0b1033", "midnight blue"),
    ("#7b5ea7", "lavender"), ("#4b2a6b", "plum"), ("#b07ab8", "orchid"),
]


@app.template_filter("color_name")
def color_name(hex_color):
    """'#8a1f1f' -> 'blood red': the nearest named color, as people see it"""
    try:
        mine = to_lab(hex_color)
    except (ValueError, TypeError):
        return ""
    return min(COLOR_NAMES, key=lambda pair: math.dist(mine, to_lab(pair[0])))[1]


@app.route("/access")
def access():
    count("access")
    return render_template("access.html")


def same_colors(palette, title="", n=6):
    """Books from the research shelf whose covers look like this palette.
    The main colors count most: each color of this cover looks for its twin on the other one."""
    if not palette:
        return []
    mine = [to_lab(c) for c in palette[:3]]
    weights = [3, 2, 1][:len(mine)]
    scored = []
    for row in game_data()["rows"]:
        if row["title"].strip().lower() == title.strip().lower():
            continue
        theirs = [to_lab(c) for c in row["palette"].split()[:3]]
        score = sum(w * min(math.dist(c, t) + 12 * i for i, t in enumerate(theirs))
                    for w, c in zip(weights, mine)) / sum(weights)
        scored.append((score, row))
    scored.sort(key=lambda pair: pair[0])
    seen, found = set(), []
    for score, row in scored:
        if row["title"].lower() in seen:
            continue
        seen.add(row["title"].lower())
        found.append({"title": row["title"], "genre": GENRES.get(row["genre"], ""), "palette": row["palette"].split(),
                      "cover": f"https://covers.openlibrary.org/b/id/{row['cover_id']}-M.jpg"})
        if len(found) == n:
            break
    return found


@app.route("/colors")
def colors():
    """Find a book by its color: the 1,200 research covers, matched in the browser"""
    count("colors")
    books = [{"id": r["cover_id"], "t": r["title"], "g": GENRES.get(r["genre"], ""), "p": r["palette"].split()}
             for r in game_data()["rows"]]
    return render_template("colors.html", books=books, color_names=COLOR_NAMES)


@app.route("/research/guesses.csv")
def guesses_csv():
    """The raw data of part 2, open for anyone to check. No reader ids, only answers."""
    db = notes_db()
    rows = db.execute(f"SELECT day, cover_id, genre, guess, correct, computer_correct FROM ({FIRST_GUESSES}) ORDER BY id").fetchall()
    db.close()
    lines = ["day,cover_id,genre,guess,correct,computer_correct"]
    lines += [",".join(str(r[k]) for k in ("day", "cover_id", "genre", "guess", "correct", "computer_correct")) for r in rows]
    return Response("\n".join(lines) + "\n", mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=shelf-and-screen-guesses.csv"})


research_wall_cache = []


def research_wall():
    """64 real covers from the study, 8 from each genre, mixed the same way every time"""
    if not research_wall_cache:
        try:
            with open(os.path.join(BASE_DIR, "research_covers.csv"), encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        except OSError:
            return []
        by_genre = {}
        for row in rows:
            if row.get("cover_id"):
                by_genre.setdefault(row["genre"], []).append(row)
        mixed = []
        for genre, books in sorted(by_genre.items()):
            mixed += random.Random(genre).sample(books, min(8, len(books)))
        random.Random("wall").shuffle(mixed)
        research_wall_cache.extend({"id": r["cover_id"], "title": r["title"], "genre": r["genre"],
                                    "color": (r.get("palette") or "#2a2650").split()[0]} for r in mixed)
    return research_wall_cache


@app.route("/research")
def research():
    """Can you judge a book by its cover? Results made by research.py"""
    try:
        with open(os.path.join(BASE_DIR, "research_results.json"), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = None
    count("research")
    return render_template("research.html", data=data, daily=False, live=people_vs_machine(),
                           wall=research_wall())


@app.route("/api/readable/<work_id>")
def api_readable(work_id):
    """Tells the book page if this book can be read for free"""
    try:
        free = find_readable(work_id)
    except requests.RequestException:
        free = None
    return jsonify({"readable": free is not None})


@app.route("/api/book/<work_id>")
def api_book(work_id):
    """Short info about a book, used by the "+" button to add it to the shelf"""
    try:
        info = get_book(work_id)
    except requests.RequestException:
        return jsonify({"error": "could not load this book"}), 502

    return jsonify({
        "id": info["id"],
        "title": info["title"],
        "cover": info["cover"],
        "palette": info["palette"],
        "mood": MOODS[info["mood_key"]]["name"] if info["mood_key"] else ""
    })


@app.route("/api/event/<kind>", methods=["POST"])
def api_event(kind):
    """Small things that happen in the browser: unwrapping a blind date, downloading a sky poster"""
    if kind in ("unwrap", "poster", "sound", "share"):
        count(kind)
    return jsonify({"ok": True})


@app.route("/api/cover/<int:cover_id>")
def cover_image(cover_id):
    """Pass an Open Library cover through our own site, so the share card can draw it"""
    try:
        r = requests.get(f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg", timeout=10)
        r.raise_for_status()
    except requests.RequestException:
        return Response(status=404)
    return Response(r.content, mimetype=r.headers.get("Content-Type", "image/jpeg"),
                    headers={"Cache-Control": "public, max-age=86400"})


@app.route("/api/notes/<work_id>", methods=["GET"])
def get_notes(work_id):
    """All margin notes for a range of paragraphs of one book"""
    start = request.args.get("start", 0, type=int)
    end = request.args.get("end", 0, type=int)

    db = notes_db()
    rows = db.execute(
        "SELECT id, paragraph, text, place, created FROM notes "
        "WHERE work_id = ? AND paragraph BETWEEN ? AND ? AND reports < ? ORDER BY created",
        (work_id, start, end, REPORTS_TO_HIDE)
    ).fetchall()
    db.close()

    notes = {}
    for row in rows:
        notes.setdefault(str(row["paragraph"]), []).append({
            "id": row["id"],
            "text": row["text"],
            "place": row["place"],
            "created": row["created"],
        })
    return jsonify({"notes": notes})


@app.route("/api/notes/<work_id>", methods=["POST"])
def add_note(work_id):
    """Leave an anonymous note on the margin of a paragraph"""
    data = request.get_json(silent=True) or {}
    text = " ".join(str(data.get("text", "")).split())
    place = " ".join(str(data.get("place", "")).split())[:40]
    paragraph = data.get("paragraph")

    if not isinstance(paragraph, int) or paragraph < 0:
        return jsonify({"error": "unknown paragraph"}), 400
    if not 1 <= len(text) <= 140:
        return jsonify({"error": "a note must be 1 to 140 characters"}), 400
    if re.search(r"https?://|www\.", text, re.IGNORECASE):
        return jsonify({"error": "links are not allowed in notes"}), 400
    if BAD_WORDS.search(text) or BAD_WORDS.search(place):
        return jsonify({"error": "let's keep the margins kind"}), 400

    # One note every 10 seconds from one person, so nobody can flood the margins
    visitor = request.cookies.get("reader") or request.headers.get("X-Forwarded-For", request.remote_addr or "")
    now = time.time()
    if now - last_note_time.get(visitor, 0) < 10:
        return jsonify({"error": "take a breath and try again in a few seconds"}), 429
    last_note_time[visitor] = now

    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db = notes_db()
    cursor = db.execute(
        "INSERT INTO notes (work_id, paragraph, text, place, created) VALUES (?, ?, ?, ?, ?)",
        (work_id, paragraph, text, place, created)
    )
    note_id = cursor.lastrowid
    db.commit()
    db.close()
    count("note")

    return jsonify({"note": {"id": note_id, "text": text, "place": place, "created": created}})


def visitor_id():
    """The reader's anonymous id: from their cookie, or the one they are getting right now"""
    return request.cookies.get("reader") or getattr(request, "new_reader", "") or request.remote_addr or ""


def ago(iso):
    """'3 hours ago' for an ISO time"""
    seconds = (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds()
    for size, name in ((86400 * 30, "month"), (86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            n = int(seconds // size)
            return f"{n} {name}{'s' if n > 1 else ''} ago"
    return "just now"


@app.route("/api/letter/<work_id>", methods=["GET"])
def get_letter(work_id):
    """The newest letter for this book from someone else, and whether I already wrote one"""
    me = visitor_id()
    db = notes_db()
    row = db.execute(
        "SELECT id, text, place, created FROM letters WHERE work_id = ? AND visitor != ? AND reports < ? "
        "ORDER BY id DESC LIMIT 1", (work_id, me, REPORTS_TO_HIDE)).fetchone()
    mine = db.execute("SELECT text FROM letters WHERE work_id = ? AND visitor = ?", (work_id, me)).fetchone()
    total = db.execute("SELECT COUNT(*) FROM letters WHERE work_id = ? AND reports < ?", (work_id, REPORTS_TO_HIDE)).fetchone()[0]
    db.close()
    letter = None
    if row:
        letter = {"id": row["id"], "text": row["text"], "place": row["place"], "ago": ago(row["created"])}
    return jsonify({"letter": letter, "mine": mine["text"] if mine else None, "total": total})


@app.route("/api/letter/<work_id>", methods=["POST"])
def write_letter(work_id):
    """Leave one letter on the last page of a book for whoever finishes it next"""
    data = request.get_json(silent=True) or {}
    text = " ".join(str(data.get("text", "")).split())
    place = " ".join(str(data.get("place", "")).split())[:40]
    if not 2 <= len(text) <= 280:
        return jsonify({"error": "a letter is 2 to 280 characters"}), 400
    if re.search(r"https?://|www\.", text, re.IGNORECASE):
        return jsonify({"error": "links are not allowed in letters"}), 400
    if BAD_WORDS.search(text) or BAD_WORDS.search(place):
        return jsonify({"error": "let's keep the letters kind"}), 400
    me = visitor_id()
    now = time.time()
    if now - last_note_time.get("letter:" + me, 0) < 30:
        return jsonify({"error": "take a breath and try again in a few seconds"}), 429
    last_note_time["letter:" + me] = now
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db = notes_db()
    # one letter per reader per book: writing again replaces it
    db.execute("DELETE FROM letters WHERE work_id = ? AND visitor = ?", (work_id, me))
    db.execute("INSERT INTO letters (work_id, visitor, text, place, created) VALUES (?, ?, ?, ?, ?)",
               (work_id, me, text, place, created))
    db.commit()
    db.close()
    count("letter")
    return jsonify({"saved": True})


@app.route("/api/letter/report/<int:letter_id>", methods=["POST"])
def report_letter(letter_id):
    db = notes_db()
    db.execute("UPDATE letters SET reports = reports + 1 WHERE id = ?", (letter_id,))
    db.commit()
    db.close()
    return jsonify({"reported": True})


@app.route("/api/together", methods=["POST"])
def start_together():
    """Start reading a book together: returns a short code to send to a friend"""
    data = request.get_json(silent=True) or {}
    work_id = str(data.get("work_id", ""))[:40]
    if not work_id:
        return jsonify({"error": "which book?"}), 400
    code = secrets.token_urlsafe(5)
    return jsonify({"code": code})


@app.route("/api/together/<code>", methods=["POST"])
def step_together(code):
    """Tell the group which page I'm on, and hear where everyone else is"""
    data = request.get_json(silent=True) or {}
    work_id = str(data.get("work_id", ""))[:40]
    name = " ".join(str(data.get("name", "")).split())[:24]
    page = data.get("page")
    total = data.get("total")
    if not work_id or not isinstance(page, int) or page < 1 or BAD_WORDS.search(name):
        return jsonify({"error": "bad step"}), 400
    me = visitor_id()
    db = notes_db()
    group = db.execute("SELECT visitor FROM together WHERE code = ?", (code,)).fetchall()
    if len(group) >= 6 and me not in [row["visitor"] for row in group]:
        db.close()
        return jsonify({"error": "this reading group is full (6 readers)"}), 409
    first = db.execute("SELECT work_id FROM together WHERE code = ? LIMIT 1", (code,)).fetchone()
    if first and first["work_id"] != work_id:
        db.close()
        return jsonify({"error": "this group is reading another book"}), 409
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db.execute("INSERT INTO together (code, work_id, visitor, name, page, total, updated) VALUES (?, ?, ?, ?, ?, ?, ?) "
               "ON CONFLICT(code, visitor) DO UPDATE SET name = excluded.name, page = excluded.page, total = excluded.total, updated = excluded.updated",
               (code, work_id, me, name, page, total if isinstance(total, int) else None, now))
    db.commit()
    rows = db.execute("SELECT name, page, total, updated FROM together WHERE code = ? AND visitor != ? ORDER BY updated DESC",
                      (code, me)).fetchall()
    db.close()
    return jsonify({"friends": [{"name": row["name"] or "a friend", "page": row["page"], "total": row["total"], "ago": ago(row["updated"])}
                                for row in rows]})


CLUB_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


@app.route("/api/club", methods=["POST"])
def create_club():
    """A teacher or librarian starts a club for one book and gets a short code"""
    data = request.get_json(silent=True) or {}
    work_id = str(data.get("work_id", ""))[:40]
    title = " ".join(str(data.get("title", "")).split())[:120]
    name = " ".join(str(data.get("name", "")).split())[:60]
    if not work_id or not title or not 2 <= len(name) <= 60 or BAD_WORDS.search(name):
        return jsonify({"error": "give the club a name"}), 400
    db = notes_db()
    while True:
        code = "".join(secrets.choice(CLUB_LETTERS) for _ in range(6))
        if not db.execute("SELECT 1 FROM clubs WHERE code = ?", (code,)).fetchone():
            break
    db.execute("INSERT INTO clubs (code, work_id, title, name, created) VALUES (?, ?, ?, ?, ?)",
               (code, work_id, title, name, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    db.commit()
    db.close()
    count("club_new")
    return jsonify({"code": code})


@app.route("/api/club/<code>", methods=["POST"])
def club_step(code):
    """A member's page in the club book (no name is ever stored)"""
    data = request.get_json(silent=True) or {}
    page, total = data.get("page"), data.get("total")
    if not isinstance(page, int) or page < 1:
        return jsonify({"error": "bad page"}), 400
    db = notes_db()
    club = db.execute("SELECT code FROM clubs WHERE code = ?", (code.upper(),)).fetchone()
    if club:
        db.execute("INSERT INTO club_members (code, visitor, page, total, updated) VALUES (?, ?, ?, ?, ?) "
                   "ON CONFLICT(code, visitor) DO UPDATE SET page = MAX(page, excluded.page), total = excluded.total, updated = excluded.updated",
                   (code.upper(), visitor_id(), page, total if isinstance(total, int) else None,
                    datetime.now(timezone.utc).isoformat(timespec="seconds")))
        db.commit()
    db.close()
    return jsonify({"ok": bool(club)})


@app.route("/club", methods=["GET", "POST"])
def club_door():
    """Enter a club code"""
    if request.method == "POST":
        code = "".join(ch for ch in request.form.get("code", "").upper() if ch.isalnum())
        return redirect(url_for("club_page", code=code))
    count("club_door")
    return render_template("club.html", club=None)


@app.route("/club/<code>")
def club_page(code):
    """The club: the book, how far the group has read together, and their notes"""
    code = code.upper()
    db = notes_db()
    club = db.execute("SELECT * FROM clubs WHERE code = ?", (code,)).fetchone()
    if not club:
        db.close()
        return render_template("club.html", club=None, missing=code), 404
    members = db.execute("SELECT page, total, updated FROM club_members WHERE code = ?", (code,)).fetchall()
    notes = db.execute("SELECT paragraph, text, created FROM notes WHERE work_id = ? AND created >= ? AND reports < ? ORDER BY id DESC",
                       (club["work_id"], club["created"], REPORTS_TO_HIDE)).fetchall()
    letters = db.execute("SELECT COUNT(*) FROM letters WHERE work_id = ? AND created >= ?", (club["work_id"], club["created"])).fetchone()[0]
    db.close()
    count("club")
    # how far the group got: five steps from "just started" to "finished"
    steps = [0, 0, 0, 0, 0]
    for m in members:
        share = m["page"] / m["total"] if m["total"] else 0
        steps[4 if share >= 1 else min(3, int(share * 4))] += 1
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    return render_template("club.html", club=club, members=len(members), steps=steps,
                           active=sum(1 for m in members if m["updated"] >= week_ago),
                           finished=steps[4], notes=notes[:6], note_count=len(notes), letters=letters)


definitions_cache = {}


@app.route("/api/define/<word>")
def define(word):
    """What an (often old) word means, from the Free Dictionary API, kept in memory after the first look"""
    word = word.strip().lower()
    if not re.fullmatch(r"[a-z][a-z'-]{1,29}", word):
        return jsonify({"error": "not a word"}), 400
    if word not in definitions_cache:
        try:
            response = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}", timeout=8)
            entries = response.json() if response.status_code == 200 else []
        except (requests.RequestException, ValueError):
            return jsonify({"error": "the dictionary didn't answer"}), 503
        meanings = []
        for entry in entries if isinstance(entries, list) else []:
            for meaning in entry.get("meanings", []):
                for d in meaning.get("definitions", [])[:2]:
                    meanings.append({"part": meaning.get("partOfSpeech", ""), "text": d.get("definition", ""),
                                     "example": d.get("example", "")})
        definitions_cache[word] = {"word": word, "meanings": meanings[:3]}
        if len(definitions_cache) > 5000:
            definitions_cache.pop(next(iter(definitions_cache)))
    return jsonify(definitions_cache[word])


# ---------- the library in other languages ----------
# The site is written in English. A reader can switch to another language: every piece of text on the
# page, including the books themselves, is machine-translated paragraph by paragraph and kept in the
# database, so each paragraph is translated only once for everyone.
LANGUAGES = {
    "en": "English", "ru": "Русский", "es": "Español", "kk": "Қазақша", "fr": "Français", "de": "Deutsch",
    "pt": "Português", "it": "Italiano", "tr": "Türkçe", "zh-CN": "中文", "ja": "日本語",
    "ko": "한국어", "hi": "हिन्दी",
}


@app.context_processor
def languages_for_templates():
    return {"languages": LANGUAGES}


def translations_db():
    db = notes_db()
    db.execute("""CREATE TABLE IF NOT EXISTS translations (
        lang TEXT NOT NULL, source TEXT NOT NULL, text TEXT NOT NULL, PRIMARY KEY (lang, source))""")
    return db


def google_translate(text, lang):
    """One piece of English text into another language (Google Translate's free web endpoint)"""
    response = requests.get("https://translate.googleapis.com/translate_a/single",
                            params={"client": "gtx", "sl": "en", "tl": lang, "dt": "t", "q": text}, timeout=20)
    response.raise_for_status()
    return "".join(part[0] for part in response.json()[0] if part and part[0])


def machine_translate(texts, lang):
    """Many short texts at once: joined by line breaks into requests of about 1800 characters,
    then split again. If the lines don't come back one for one, those texts go one at a time."""
    batches, batch = [], []
    for text in texts:
        if batch and sum(len(t) + 1 for t in batch) + len(text) > 1800:
            batches.append(batch)
            batch = []
        batch.append(text)
    if batch:
        batches.append(batch)

    def one(batch):
        lines = google_translate("\n".join(batch), lang).split("\n")
        if len(lines) == len(batch):
            return [line.strip() for line in lines]
        return [google_translate(t, lang).strip() for t in batch]

    # all the batches of a page at the same time, so a new page is translated in about a second
    with ThreadPoolExecutor(max_workers=6) as pool:
        return [line for result in pool.map(one, batches) for line in result]


@app.route("/api/translate", methods=["POST"])
def translate():
    """Translate the texts of one page. Known ones come from the database; the rest are translated now."""
    data = request.get_json(silent=True) or {}
    lang, texts = data.get("lang"), data.get("texts")
    if lang not in LANGUAGES or lang == "en":
        return jsonify({"error": "unknown language"}), 400
    if not isinstance(texts, list) or not texts or len(texts) > 150 \
            or not all(isinstance(t, str) and 0 < len(t) <= 5000 for t in texts) or sum(map(len, texts)) > 40000:
        return jsonify({"error": "send up to 150 texts"}), 400
    texts = [" ".join(t.split()) for t in texts]
    db = translations_db()
    known = {}
    for i in range(0, len(texts), 500):
        chunk = texts[i:i + 500]
        rows = db.execute("SELECT source, text FROM translations WHERE lang = ? AND source IN (%s)" % ",".join("?" * len(chunk)),
                          [lang] + chunk).fetchall()
        known.update({row["source"]: row["text"] for row in rows})
    missing = list(dict.fromkeys(t for t in texts if t not in known))
    if missing:
        try:
            for source, text in zip(missing, machine_translate(missing, lang)):
                if text:
                    known[source] = text
                    db.execute("INSERT OR REPLACE INTO translations (lang, source, text) VALUES (?, ?, ?)", (lang, source, text))
            db.commit()
        except (requests.RequestException, ValueError, IndexError, TypeError):
            pass  # what we couldn't translate stays in English this time and is tried again next time
    db.close()
    return jsonify({"texts": [known.get(t) for t in texts]})


FEELINGS = ["moved", "comforted", "haunted", "hopeful", "restless", "amused", "lonely", "in love"]


@app.route("/api/feeling/<work_id>", methods=["GET", "POST"])
def feeling(work_id):
    """How did this book make you feel? Everyone sees how others felt."""
    me = visitor_id()
    db = notes_db()
    if request.method == "POST":
        chosen = (request.get_json(silent=True) or {}).get("feeling")
        if chosen not in FEELINGS:
            db.close()
            return jsonify({"error": "unknown feeling"}), 400
        db.execute("INSERT OR REPLACE INTO feelings (work_id, visitor, feeling) VALUES (?, ?, ?)", (work_id, me, chosen))
        db.commit()
        count("feeling")
    rows = db.execute("SELECT feeling, COUNT(*) AS n FROM feelings WHERE work_id = ? GROUP BY feeling", (work_id,)).fetchall()
    mine = db.execute("SELECT feeling FROM feelings WHERE work_id = ? AND visitor = ?", (work_id, me)).fetchone()
    db.close()
    counts = {row["feeling"]: row["n"] for row in rows}
    return jsonify({"feelings": FEELINGS, "counts": counts, "total": sum(counts.values()), "mine": mine["feeling"] if mine else None})


@app.route("/api/gift", methods=["POST"])
def make_gift():
    """Give a book with a dedication, like writing on the first page of a real one"""
    data = request.get_json(silent=True) or {}
    work_id = str(data.get("work_id", ""))[:40]
    title = " ".join(str(data.get("title", "")).split())[:120]
    dedication = " ".join(str(data.get("dedication", "")).split())
    sender = " ".join(str(data.get("sender", "")).split())[:40]
    if not work_id or not title or not 2 <= len(dedication) <= 300:
        return jsonify({"error": "write a few words for the first page (up to 300)"}), 400
    if re.search(r"https?://|www\.", dedication, re.IGNORECASE) or BAD_WORDS.search(dedication) or BAD_WORDS.search(sender):
        return jsonify({"error": "let's keep the dedication kind"}), 400
    code = secrets.token_urlsafe(6)
    db = notes_db()
    db.execute("INSERT INTO gifts (code, work_id, title, dedication, sender, created) VALUES (?, ?, ?, ?, ?, ?)",
               (code, work_id, title, dedication, sender, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    db.commit()
    db.close()
    count("gift")
    return jsonify({"link": "/gift/" + code})


@app.route("/gift/<code>")
def open_gift(code):
    db = notes_db()
    gift = db.execute("SELECT * FROM gifts WHERE code = ?", (code,)).fetchone()
    db.close()
    if not gift:
        abort(404)
    count("gift_open")
    return render_template("gift.html", gift=gift)


@app.route("/little-library", methods=["GET", "POST"])
def little_library():
    """Take a slip, leave a slip: book recommendations passed between strangers"""
    me = visitor_id()
    message = None
    if request.method == "POST":
        title = " ".join(request.form.get("title", "").split())[:100]
        why = " ".join(request.form.get("why", "").split())
        if not title or not 3 <= len(why) <= 200:
            message = "Write the book and a few words about why (up to 200)."
        elif re.search(r"https?://|www\.", why + title, re.IGNORECASE) or BAD_WORDS.search(why + " " + title):
            message = "Let's keep the slips kind, and without links."
        else:
            db = notes_db()
            db.execute("INSERT INTO slips (visitor, title, why, created) VALUES (?, ?, ?, ?)",
                       (me, title, why, datetime.now(timezone.utc).isoformat(timespec="seconds")))
            db.commit()
            db.close()
            count("slip")
            message = "Your slip is in the box. Someone will pull it out one night."
    db = notes_db()
    slip = db.execute("SELECT id, title, why, created FROM slips WHERE visitor != ? AND reports < ? ORDER BY RANDOM() LIMIT 1",
                      (me, REPORTS_TO_HIDE)).fetchone()
    total = db.execute("SELECT COUNT(*) FROM slips WHERE reports < ?", (REPORTS_TO_HIDE,)).fetchone()[0]
    db.close()
    count("little_library")
    return render_template("little_library.html", slip=slip, ago=ago(slip["created"]) if slip else "", total=total, message=message)


@app.route("/api/slip/report/<int:slip_id>", methods=["POST"])
def report_slip(slip_id):
    db = notes_db()
    db.execute("UPDATE slips SET reports = reports + 1 WHERE id = ?", (slip_id,))
    db.commit()
    db.close()
    return jsonify({"reported": True})


def pages_this_month():
    """How many pages the whole library read this month, together"""
    db = notes_db()
    n = db.execute("SELECT COUNT(*) FROM events WHERE kind = 'read' AND day >= ?",
                   (datetime.now(timezone.utc).date().replace(day=1).isoformat(),)).fetchone()[0]
    db.close()
    return n


def tonight_in_the_library():
    """What real readers are doing: who is here, and the newest notes in the margins"""
    db = notes_db()
    rows = db.execute(
        "SELECT work_id, paragraph, text, place, created FROM notes WHERE reports < ? ORDER BY id DESC LIMIT 12",
        (REPORTS_TO_HIDE,)).fetchall()
    letters = db.execute("SELECT COUNT(*) FROM letters WHERE reports < ?", (REPORTS_TO_HIDE,)).fetchone()[0]
    db.close()
    notes, seen = [], set()
    for row in rows:
        if row["work_id"] in seen:
            continue        # one note per book, so one busy book doesn't fill the whole shelf
        seen.add(row["work_id"])
        title = (book_cache.get(row["work_id"]) or {}).get("title")
        if not title:
            continue
        notes.append({"text": row["text"], "place": row["place"], "ago": ago(row["created"]), "title": title,
                      "link": f"/read/{row['work_id']}?p={row['paragraph']}"})
        if len(notes) == 3:
            break
    return {"readers": readers_now(), "notes": notes, "letters": letters, "pages": pages_this_month(),
            "month": datetime.now(timezone.utc).strftime("%B")}


@app.route("/api/notes/report/<int:note_id>", methods=["POST"])
def report_note(note_id):
    """A reader thinks a note is unkind: after a few reports it disappears"""
    db = notes_db()
    db.execute("UPDATE notes SET reports = reports + 1 WHERE id = ?", (note_id,))
    db.commit()
    db.close()
    return jsonify({"ok": True})


@app.route("/admin")
def admin():
    """Diana's page: how many readers came, and all the notes (with a delete button)"""
    key = request.args.get("key", "")
    if not is_admin(key):
        return render_template("message.html", title="Nothing here",
                               text="This page is only for the keeper of the library."), 404

    db = notes_db()
    week_ago = (datetime.now(timezone.utc).date() - timedelta(days=6)).isoformat()

    def number(sql, *args):
        return db.execute(sql, args).fetchone()[0]

    stats = {
        "readers": number("SELECT COUNT(DISTINCT visitor) FROM events"),
        # the same, for this month and for today (days are kept as 2026-12-09, so the month is its first 7 letters)
        "readers_month": number("SELECT COUNT(DISTINCT visitor) FROM events WHERE substr(day, 1, 7) = ?",
                                datetime.now(timezone.utc).date().isoformat()[:7]),
        "readers_today": number("SELECT COUNT(DISTINCT visitor) FROM events WHERE day = ?",
                                datetime.now(timezone.utc).date().isoformat()),
        "readers_week": number("SELECT COUNT(DISTINCT visitor) FROM events WHERE day >= ?", week_ago),
        "pages_read": number("SELECT COUNT(*) FROM events WHERE kind = 'read'"),
        "books_opened": number("SELECT COUNT(*) FROM events WHERE kind = 'book'"),
        "unwrapped": number("SELECT COUNT(*) FROM events WHERE kind = 'unwrap'"),
        "posters": number("SELECT COUNT(*) FROM events WHERE kind = 'poster'"),
        "notes": number("SELECT COUNT(*) FROM notes WHERE reports < ?", REPORTS_TO_HIDE),
        "places": number("SELECT COUNT(DISTINCT place) FROM notes WHERE place != ''"),
    }
    db.close()
    stats["cards"] = card_count()
    db = notes_db()
    days = db.execute(
        "SELECT day, COUNT(DISTINCT visitor) AS readers FROM events "
        "WHERE day >= ? GROUP BY day ORDER BY day", (week_ago,)
    ).fetchall()
    notes = db.execute(
        "SELECT id, work_id, text, place, created, reports FROM notes ORDER BY reports DESC, created DESC LIMIT 200"
    ).fetchall()
    db.close()

    return render_template("admin.html", stats=stats, days=days, notes=notes, key=key,
                           reports_to_hide=REPORTS_TO_HIDE)


def library_numbers():
    """Public, anonymous totals for the About page: no one can be recognized from them"""
    db = notes_db()
    number = lambda sql, *args: db.execute(sql, args).fetchone()[0]
    found = {
        "readers": number("SELECT COUNT(DISTINCT visitor) FROM events"),
        "readers_month": number("SELECT COUNT(DISTINCT visitor) FROM events WHERE substr(day, 1, 7) = ?",
                                datetime.now(timezone.utc).date().isoformat()[:7]),
        "readers_today": number("SELECT COUNT(DISTINCT visitor) FROM events WHERE day = ?",
                                datetime.now(timezone.utc).date().isoformat()),
        "books": number("SELECT COUNT(*) FROM events WHERE kind = 'book'"),
        "pages": number("SELECT COUNT(*) FROM events WHERE kind = 'read'"),
        "notes": number("SELECT COUNT(*) FROM notes WHERE reports < ?", REPORTS_TO_HIDE),
    }
    db.close()
    found["cards"] = card_count()
    found["guesses"] = people_vs_machine()["total"]
    return found


@app.route("/about")
def about():
    count("about")
    with open(os.path.join(BASE_DIR, "research_results.json"), encoding="utf-8") as file:
        research = json.load(file)
    return render_template("about.html", numbers=library_numbers(), research=research,
                           live=people_vs_machine(), classics=len(PICKS_POOL))


@app.route("/admin/delete/<int:note_id>", methods=["POST"])
def admin_delete(note_id):
    key = request.form.get("key", "")
    if not is_admin(key):
        return "", 404
    db = notes_db()
    db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()
    db.close()
    return redirect(url_for("admin", key=key))

from extras import extras
app.register_blueprint(extras)
from cards import cards, card_count
app.register_blueprint(cards)
from puzzles import puzzles
app.register_blueprint(puzzles)
