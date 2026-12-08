# Parts of this file written with help from Claude.
import csv
import os
import re

import requests

PAGE_SIZE = 3500  # about one comfortable screen of text

# The Project Gutenberg catalog: a list of all ~75,000 free books
CATALOG_URL = "https://aleph.pglaf.org/cache/epub/feeds/pg_catalog.csv"
CATALOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pg_catalog.csv")

# Remembered after the first time
catalog = {}
pages_cache = {}

# "CHAPTER I", "Chapter 1", "I", "Letter 1", "Stave One"... = the real start of a book
FIRST_CHAPTER = re.compile(
    r"^(?:(?:chapter|letter|stave|book|part|volume)\s+)?(?:i|1|one)(?:[.:\s].*)?$"
)
# where the book itself starts and ends inside the Project Gutenberg file
START = re.compile(r"\*\*\* ?START OF (?:THE |THIS )?PROJECT GUTENBERG[^*]*\*\*\*", re.IGNORECASE)
END = re.compile(r"\*\*\* ?END OF (?:THE |THIS )?PROJECT GUTENBERG|^End of (?:the )?Project Gutenberg", re.IGNORECASE | re.MULTILINE)
# a line made only of dashes, stars or underscores = a break between scenes
DIVIDER = re.compile(r"^[\s\-*_=~.]{3,}$")


def clean_title(title):
    """'The Picture of Dorian Gray: a novel' -> 'picture of dorian gray'"""
    title = title.lower().replace("’", "'")
    title = re.split(r"[:;(\n\r]", title)[0]
    title = re.sub(r"[^a-z0-9' ]", " ", title)
    title = re.sub(r"^(the|a|an) ", "", title.strip())
    return " ".join(title.split())


def nice_author(authors):
    """'Fitzgerald, F. Scott (Francis Scott), 1896-1940' -> 'F. Scott Fitzgerald'"""
    first = re.sub(r"\s*\(.*?\)", "", authors.split(";")[0])
    parts = [p.strip() for p in first.split(",") if p.strip() and not any(ch.isdigit() for ch in p)]
    if len(parts) >= 2:
        return parts[1] + " " + parts[0]
    return parts[0] if parts else "Unknown"


def load_catalog():
    """Read the Project Gutenberg catalog once and remember it"""
    if catalog:
        return
    if not os.path.exists(CATALOG_FILE):
        response = requests.get(CATALOG_URL, timeout=120)
        response.raise_for_status()
        with open(CATALOG_FILE, "wb") as file:
            file.write(response.content)

    try:
        with open(CATALOG_FILE, encoding="utf-8", errors="replace", newline="") as file:
            for row in csv.DictReader(file):
                # the catalog is huge and written by many people: a row can miss fields or be broken,
                # so every value is checked, and a bad row is skipped instead of stopping everything
                title, language, authors = row.get("Title") or "", row.get("Language") or "", row.get("Authors") or ""
                number = (row.get("Text#") or "").strip()
                if row.get("Type") != "Text" or "en" not in language or not number.isdigit():
                    continue
                key = clean_title(title)
                if not key:
                    continue
                # one title can mean many books (and many editions), so keep them all
                catalog.setdefault(key, []).append({
                    "id": int(number),
                    "title": title.split("\n")[0].strip(),
                    "author": nice_author(authors),
                    "authors": authors.lower(),
                })
    except csv.Error:
        # a half-downloaded catalog: throw it away so it's downloaded again next time
        catalog.clear()
        os.remove(CATALOG_FILE)
        raise OSError("the Project Gutenberg catalog was broken")
    for books in catalog.values():
        books.sort(key=lambda b: b["id"])


def same_author(wanted, authors):
    """'F. Scott Fitzgerald' and 'Fitzgerald, F. Scott (Francis Scott), 1896-1940' are the same person"""
    words = re.findall(r"[a-z]+", wanted.lower().replace("’", "'"))
    words = [w for w in words if len(w) > 2]
    return bool(words) and words[-1] in authors


def find_free_book(title, author=None):
    """Find a free public-domain copy of this book on Project Gutenberg.

    The title alone is not enough: "Twilight" or "Wonder" on Project Gutenberg
    is a different, much older (and often tiny) book than the one people mean.
    So the author has to match too.
    """
    load_catalog()
    books = catalog.get(clean_title(title), [])
    if author:
        books = [b for b in books if same_author(author, b["authors"])]
    if not books:
        return None
    # many editions of one book: the oldest one is usually the classic text,
    # the others are kept in case it turns out to be only a part or an excerpt
    found = books[0]
    return {
        "id": found["id"],
        "others": [b["id"] for b in books[1:4]],
        "title": found["title"],
        "author": found["author"],
        "url": f"https://aleph.pglaf.org/cache/epub/{found['id']}/pg{found['id']}.txt",
    }


def skip_front_matter(paragraphs):
    """Start the book at chapter one, without the title page and table of contents"""
    # chapter one is near the beginning; a "Chapter I" deep inside is a later part
    # of the book, and starting there would hide most of it
    limit = max(40, len(paragraphs) // 6)
    for i, paragraph in enumerate(paragraphs[:limit]):
        line = paragraph["text"].lower()
        if len(line) > 60 or not FIRST_CHAPTER.match(line) or line.startswith("i ii"):
            continue
        # a real chapter is followed by real text, a table of contents is not
        following = paragraphs[i + 1:i + 6]
        if any(len(p["text"]) > 200 for p in following):
            return paragraphs[i:]
    return paragraphs


# Project Gutenberg has several mirrors; if one is down, the next one is tried
MIRRORS = [
    "https://aleph.pglaf.org/cache/epub/{id}/pg{id}.txt",
    "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt",
]
# fewer pages than this looks like a part of a book, not the whole novel
SHORT_BOOK = 25


def download(book_id):
    """The plain text of one Project Gutenberg book, from the first mirror that answers"""
    error = None
    for mirror in MIRRORS:
        try:
            response = requests.get(mirror.format(id=book_id), timeout=30)
            response.raise_for_status()
            response.encoding = "utf-8"
            return response.text.replace("\r\n", "\n")
        except requests.RequestException as e:
            error = e
    raise error


def make_pages(text):
    """Cut a Project Gutenberg text into pages of paragraphs"""
    # Keep only the book itself, without the Project Gutenberg header and license
    start = START.search(text, 0, len(text) // 3)
    if start:
        text = text[start.end():]
    # the license is at the very end; an "END OF" in the middle is part of the story
    ends = [m for m in END.finditer(text) if m.start() > len(text) * 0.6]
    if ends:
        text = text[:ends[-1].start()]

    # Paragraphs are separated by empty lines
    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        line = " ".join(block.split())
        if not line:
            continue
        if DIVIDER.match(line):
            paragraphs.append({"text": "", "heading": False, "divider": True})
            continue
        # a chapter heading is short and in capitals or starts with "Chapter"...; a line in quotes
        # ("CAROLINE BINGLEY.") is a caption under an old illustration, not a chapter
        heading = len(line) < 60 and not line.startswith(("“", '"', "‘", "'", "[Illustration")) and (
            line.isupper() or line.lower().startswith(("chapter", "book ", "part ", "letter ", "stave "))
        )
        paragraphs.append({"text": line, "heading": heading, "divider": False})

    paragraphs = skip_front_matter(paragraphs)

    # Group paragraphs into pages; a new chapter starts a new page
    pages = []
    page = []
    size = 0
    for paragraph in paragraphs:
        if paragraph["heading"] and size > PAGE_SIZE * 0.4:
            pages.append(page)
            page = []
            size = 0
        page.append(paragraph)
        size += len(paragraph["text"])
        if size >= PAGE_SIZE:
            pages.append(page)
            page = []
            size = 0
    if page:
        pages.append(page)
    return pages


def load_pages(book):
    """The whole book, cut into pages.

    If the first edition found is suspiciously short, the other editions of the
    same book by the same author are checked too, and the longest one wins, so a
    reader never gets only a part of a novel.
    """
    if book["id"] in pages_cache:
        return pages_cache[book["id"]]

    pages = make_pages(download(book["id"]))
    if len(pages) < SHORT_BOOK:
        for other in book.get("others", []):
            try:
                longer = make_pages(download(other))
            except requests.RequestException:
                continue
            if len(longer) > len(pages):
                pages = longer

    pages_cache[book["id"]] = pages
    return pages


def nice_heading(text):
    """'CHAPTER VI. THE BALL' -> 'Chapter VI. The Ball' (Roman numbers stay as they are)"""
    text = text.strip("[] ")      # leftovers of "[Illustration: CHAPTER I.]"
    if not text.isupper():
        return text
    words = []
    for word in text.split():
        bare = word.strip(".,:;")
        words.append(word if bare and re.fullmatch(r"(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", bare) else word.capitalize())
    return " ".join(words)


def chapters(pages):
    """The table of contents: every chapter heading and the page it is on"""
    found = []
    for number, page in enumerate(pages, start=1):
        for paragraph in page:
            if paragraph["heading"] and len(found) < 400:
                found.append({"title": nice_heading(paragraph["text"]), "page": number})
    return found
