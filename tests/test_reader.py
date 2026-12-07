"""The reader: finding the right book on Project Gutenberg and cutting it into pages"""
import gutenberg

PARA = "It is a truth universally acknowledged, that a single man must be in want of a wife. " * 6


def sample_book(chapters):
    body = "\n\n".join(f"CHAPTER {n}\n\n" + "\n\n".join([PARA] * 10) for n in range(1, chapters + 1))
    return ("The Project Gutenberg eBook\n\n*** START OF THE PROJECT GUTENBERG EBOOK SAMPLE ***\n\n"
            + body + "\n\nTHE END\n\n*** END OF THE PROJECT GUTENBERG EBOOK SAMPLE ***\n\nlicense text")


def test_clean_title():
    assert gutenberg.clean_title("The Picture of Dorian Gray: a novel") == "picture of dorian gray"
    assert gutenberg.clean_title("Frankenstein; Or, The Modern Prometheus") == "frankenstein"


def test_same_author_in_different_formats():
    assert gutenberg.same_author("F. Scott Fitzgerald", "fitzgerald, f. scott (francis scott), 1896-1940")
    assert not gutenberg.same_author("Stephenie Meyer", "someone, old")


def test_whole_book_is_kept_without_license():
    pages = gutenberg.make_pages(sample_book(30))
    text = " ".join(p["text"] for page in pages for p in page)
    assert "CHAPTER 1" in text and "CHAPTER 30" in text and "THE END" in text
    assert "license text" not in text and "START OF" not in text


def test_every_chapter_starts_a_page():
    pages = gutenberg.make_pages(sample_book(12))
    chapters = [c for c in gutenberg.chapters(pages) if c["title"].startswith("Chapter")]
    assert len(chapters) == 12
    for chapter in chapters:
        # the heading is the first thing on its page
        assert pages[chapter["page"] - 1][0]["text"].lower() == chapter["title"].lower()


def test_nice_heading_keeps_roman_numbers():
    assert gutenberg.nice_heading("CHAPTER XLII. CIVIL WAR") == "Chapter XLII. Civil War"
    assert gutenberg.nice_heading("Already nice") == "Already nice"


def test_short_edition_is_replaced_by_the_full_one(monkeypatch):
    texts = {1: sample_book(2), 2: sample_book(40)}
    monkeypatch.setattr(gutenberg, "download", lambda book_id: texts[book_id])
    gutenberg.pages_cache.clear()
    pages = gutenberg.load_pages({"id": 1, "others": [2]})
    assert len(pages) > 25
