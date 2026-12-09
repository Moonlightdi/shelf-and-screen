"""Every page of the site opens, and the daily game behaves"""
import pytest


@pytest.mark.parametrize("path", ["/", "/research", "/daily", "/colors", "/wrapped", "/offline", "/sw.js"])
def test_page_opens(client, path):
    assert client.get(path).status_code == 200


def test_missing_page_is_a_404_card(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert b"isn't in the catalog" in response.data


def test_daily_drawer_is_the_same_for_everyone(client):
    first = client.get("/api/daily").get_json()
    second = client.get("/api/daily").get_json()
    assert first == second
    assert len(first["books"]) == 5
    assert first["number"] == first["today"]


def test_archive_opens_old_drawers_but_not_future_ones(client):
    today = client.get("/api/daily").get_json()
    old = client.get("/api/daily?n=1").get_json()
    future = client.get(f"/api/daily?n={today['today'] + 5}").get_json()
    assert old["number"] == 1
    assert future["number"] == today["today"]


def test_guess_data_can_be_downloaded(client):
    response = client.get("/research/guesses.csv")
    assert response.status_code == 200
    assert response.data.startswith(b"day,cover_id,genre,guess,correct,computer_correct")


def test_only_the_first_guess_on_a_cover_counts(client):
    import app as site
    db = site.notes_db()
    for correct in (0, 1):
        db.execute("INSERT INTO guesses (day, visitor, cover_id, genre, guess, correct, computer_correct) "
                   "VALUES ('2026-12-01', 'reader', '1', 'horror', 'horror', ?, 0)", (correct,))
    db.commit()
    db.close()
    result = site.people_vs_machine()
    assert result["total"] == 1
    assert result["people_pct"] == 0


def test_short_reads_survive_when_gutenberg_is_down(client, monkeypatch):
    import extras
    import requests

    def down():
        raise requests.ConnectionError("no internet")
    monkeypatch.setattr(extras, "short_reads", down)
    response = client.get("/short")
    assert response.status_code == 503
    assert b"closed for a moment" in response.data


def test_every_page_has_a_description(client):
    for path in ("/", "/research", "/colors"):
        assert b'<meta name="description"' in client.get(path).data



def test_tonights_picks_change_every_night_but_not_during_it():
    from datetime import date
    import app as site
    monday, tuesday = date(2026, 12, 7), date(2026, 12, 8)
    assert site.tonights_picks(monday) == site.tonights_picks(monday)
    assert site.tonights_picks(monday) != site.tonights_picks(tuesday)
    assert len(set(site.tonights_picks(monday))) == site.PICKS_PER_NIGHT


def test_no_book_repeats_until_every_book_had_its_night():
    from datetime import timedelta
    import app as site
    nights = len(site.PICKS_POOL) // site.PICKS_PER_NIGHT
    seen = []
    for k in range(nights):
        seen += site.tonights_picks(site.DAILY_START + timedelta(days=k))
    assert len(seen) == len(set(seen))


def test_warm_up_works_when_the_site_starts(monkeypatch):
    # it runs in a thread at startup, so an error there would be silent
    import app as site
    monkeypatch.setattr(site, "get_shelf", lambda books: [])
    site.warm_up()


def test_about_page_shows_live_numbers(client):
    response = client.get("/about")
    assert response.status_code == 200
    assert b"So far" in response.data and b"Can you judge a book by its cover?" in response.data


def test_same_colors_finds_lookalike_covers():
    import app as site
    twins = site.same_colors(["#8a1f1f", "#111111", "#d9c8a0"], "Some Title")
    assert len(twins) == 6
    assert len({t["title"] for t in twins}) == 6


def test_new_year_season_is_december_to_january_10():
    from datetime import date
    import app as site
    assert site.is_winter(date(2026, 12, 1)) and site.is_winter(date(2027, 1, 10))
    assert not site.is_winter(date(2026, 11, 30)) and not site.is_winter(date(2027, 1, 11))


def test_winter_shelf_can_be_previewed(client, monkeypatch):
    import app as site
    book = {"id": "OL1W", "title": "A Christmas Carol", "author": "Charles Dickens", "cover": ""}
    monkeypatch.setattr(site, "get_shelf", lambda books: [book])
    response = client.get("/?season=winter")
    assert response.status_code == 200
    assert b"Winter reading" in response.data


def test_reading_habit_is_on_every_page_and_the_shelf(client):
    assert b"/static/reading-habit.js" in client.get("/").data
    assert b"My reading habit" in client.get("/shelf").data


def test_a_letter_waits_for_the_next_reader(client):
    first = client.post("/api/letter/OL1W", json={"text": "Read the last chapter twice.", "place": "Almaty"})
    assert first.get_json()["saved"]
    # the writer doesn't get their own letter back...
    assert client.get("/api/letter/OL1W").get_json()["letter"] is None
    # ...but the next reader does
    client.set_cookie("reader", "someone-else")
    letter = client.get("/api/letter/OL1W").get_json()["letter"]
    assert letter["text"] == "Read the last chapter twice." and letter["place"] == "Almaty"


def test_letters_stay_kind_and_short(client):
    assert client.post("/api/letter/OL1W", json={"text": "x" * 281}).status_code == 400
    assert client.post("/api/letter/OL1W", json={"text": "see www.spam.com"}).status_code == 400


def test_home_shows_tonight_in_the_library(client):
    assert b"tonight in the library" in client.get("/").data


def test_feelings_are_counted_once_per_reader(client):
    client.post("/api/feeling/OL1W", json={"feeling": "moved"})
    client.post("/api/feeling/OL1W", json={"feeling": "haunted"})
    data = client.get("/api/feeling/OL1W").get_json()
    assert data["total"] == 1 and data["mine"] == "haunted"
    assert client.post("/api/feeling/OL1W", json={"feeling": "bored to death"}).status_code == 400


def test_a_gift_opens_with_its_dedication(client):
    link = client.post("/api/gift", json={"work_id": "OL1W", "title": "Emma", "dedication": "For Anya, who reads past midnight.", "sender": "D"}).get_json()["link"]
    page = client.get(link)
    assert page.status_code == 200 and b"For Anya, who reads past midnight." in page.data
    assert client.get("/gift/nope").status_code == 404


def test_little_library_passes_slips_between_strangers(client):
    client.post("/little-library", data={"title": "Jane Eyre", "why": "Read it in one winter night."})
    assert b"Jane Eyre" not in client.get("/little-library").data   # not your own slip
    client.set_cookie("reader", "another-reader")
    assert b"Jane Eyre" in client.get("/little-library").data


def test_reading_together_shows_each_others_page(client):
    code = client.post("/api/together", json={"work_id": "OL1W"}).get_json()["code"]
    client.post(f"/api/together/{code}", json={"work_id": "OL1W", "page": 12, "total": 80, "name": "Diana"})
    client.set_cookie("reader", "anya")
    friends = client.post(f"/api/together/{code}", json={"work_id": "OL1W", "page": 5, "name": "Anya"}).get_json()["friends"]
    assert friends[0]["name"] == "Diana" and friends[0]["page"] == 12
    # a group reads one book
    assert client.post(f"/api/together/{code}", json={"work_id": "OL2W", "page": 1}).status_code == 409


def test_book_club_counts_readers_without_names(client):
    code = client.post("/api/club", json={"work_id": "OL1W", "title": "Dracula", "name": "9B Literature"}).get_json()["code"]
    for reader, page in (("a", 10), ("b", 80), ("c", 40)):
        client.set_cookie("reader", reader)
        client.post(f"/api/club/{code}", json={"page": page, "total": 80})
    page = client.get(f"/club/{code.lower()}").data.decode()
    assert "9B Literature" in page and "Dracula" in page
    assert client.get("/club/NOPE00").status_code == 404



def test_old_words_are_explained(client, monkeypatch):
    import app as site

    class Answer:
        status_code = 200
        def json(self):
            return [{"meanings": [{"partOfSpeech": "noun", "definitions": [{"definition": "A person's face or facial expression.", "example": "his impassive countenance"}]}]}]
    monkeypatch.setattr(site.requests, "get", lambda url, timeout=0: Answer())
    site.definitions_cache.clear()
    data = client.get("/api/define/Countenance").get_json()
    assert data["word"] == "countenance" and data["meanings"][0]["part"] == "noun"
    assert client.get("/api/define/<script>").status_code in (400, 404)


def test_colors_have_names_in_words():
    import app as site
    assert site.color_name("#8b1e1e") == "blood red"
    assert site.color_name("#0c1135") == "midnight blue"
    assert site.color_name("not a color") == ""


def test_access_page_opens(client):
    page = client.get("/access")
    assert page.status_code == 200 and b"High contrast" in page.data


def test_the_library_cat_comes_with_every_page(client):
    page = client.get("/").get_data(as_text=True)
    assert "/static/cat.js" in page
    cat = client.get("/static/cat.js").get_data(as_text=True)
    assert "cat-hidden" in cat and "tipsToday < 6" in cat
    access = client.get("/access").get_data(as_text=True)
    assert 'id="cat-switch"' in access


def test_translation_menu_has_no_russian(client):
    page = client.get("/").get_data(as_text=True)
    assert "/static/translate.js" in page
    for name in ["English", "Español", "Қазақша"]:
        assert name in page
    assert 'data-lang="ru"' not in page


def test_translate_uses_the_cache(client, monkeypatch):
    import app as A
    calls = []

    def fake(texts, lang):
        calls.append(list(texts))
        return ["[%s] %s" % (lang, t) for t in texts]
    monkeypatch.setattr(A, "machine_translate", fake)
    r = client.post("/api/translate", json={"lang": "kk", "texts": ["read it here", "  read   it here ", "add to my shelf"]})
    assert r.get_json()["texts"] == ["[kk] read it here", "[kk] read it here", "[kk] add to my shelf"]
    assert calls == [["read it here", "add to my shelf"]]
    r = client.post("/api/translate", json={"lang": "kk", "texts": ["add to my shelf"]})
    assert r.get_json()["texts"] == ["[kk] add to my shelf"] and len(calls) == 1


def test_translate_refuses_bad_requests(client):
    assert client.post("/api/translate", json={"lang": "ru", "texts": ["hello"]}).status_code == 400
    assert client.post("/api/translate", json={"lang": "en", "texts": ["hello"]}).status_code == 400
    assert client.post("/api/translate", json={"lang": "es", "texts": []}).status_code == 400
    assert client.post("/api/translate", json={"lang": "es", "texts": ["x" * 6000]}).status_code == 400


def test_machine_translate_splits_lines_back(monkeypatch):
    import app as A
    monkeypatch.setattr(A, "google_translate", lambda text, lang: text.upper())
    assert A.machine_translate(["one", "two", "three"], "es") == ["ONE", "TWO", "THREE"]
    monkeypatch.setattr(A, "google_translate", lambda text, lang: text.replace("\n", " "))
    assert A.machine_translate(["one", "two"], "es") == ["one", "two"]


def test_sounds_to_read_by_on_every_page(client):
    page = client.get("/").get_data(as_text=True)
    assert 'id="sounds"' in page and 'id="ambience"' in page and "/static/ambience.js" in page
    for name in ["rain", "fire", "sea", "night", "clock"]:
        assert 'name="%s"' % name in page
    js = client.get("/static/ambience.js").get_data(as_text=True)
    assert "ambience-frame" in js and "window.top.ambience" in js


def test_other_ways_to_read_a_new_book(client, monkeypatch):
    import app as A

    class Answer:
        def __init__(self, data): self.data = data
        def json(self): return self.data

    def fake_get(url, **kw):
        if "openlibrary.org/search.json" in url:
            return Answer({"docs": [{"key": "/works/OL1W", "ebook_access": "borrowable"}]})
        if "googleapis.com/books" in url:
            return Answer({"items": [{"id": "abcDEF123", "accessInfo": {"embeddable": True, "viewability": "PARTIAL"}}]})
        raise AssertionError(url)
    A.other_ways_cache.clear()
    monkeypatch.setattr(A.requests, "get", fake_get)
    monkeypatch.setattr(A, "get_book", lambda w: {"title": "Dog Man"})
    monkeypatch.setattr(A, "work_author", lambda w: "Dav Pilkey")
    ways = client.get("/api/other-ways/OL1W").get_json()
    assert ways == {"borrow": "https://openlibrary.org/works/OL1W", "sample": "abcDEF123"}
    assert client.get("/api/other-ways/../x").status_code in (400, 404)
    page = client.get("/sample/OL1W/abcDEF123").get_data(as_text=True)
    assert "abcDEF123" in page and "Dog Man" in page
    assert client.get("/sample/OL1W/bad<id>").status_code == 404


def test_contents_skip_illustration_captions():
    import gutenberg as g
    text = "*** START OF THE PROJECT GUTENBERG EBOOK X ***\n\nCHAPTER I.]\n\nIt is a truth.\n\n“CAROLINE BINGLEY.”\n\nMore.\n\nCHAPTER II.\n\nText.\n"
    titles = [c["title"] for c in g.chapters(g.make_pages(text))]
    assert "Chapter I." in titles and "Chapter II." in titles
    assert not any("Bingley" in t for t in titles)


def test_emoji_books_game(client, monkeypatch):
    import puzzles
    monkeypatch.setattr(puzzles, "search_book", lambda title, author: {"id": "OL1W", "cover": "x.jpg"})
    titles = [b[0] for b in puzzles.BOOKS]
    assert len(titles) == len(set(titles)) and len(titles) >= 70
    # a round shows every book once before any comes back
    per_round = len(puzzles.BOOKS) // puzzles.PER_DAY
    seen = sum((puzzles.day_books(n) for n in range(1, per_round + 1)), [])
    assert len(seen) == len(set(seen))
    assert "Guess the book" in client.get("/daily").get_data(as_text=True)
    day = client.get("/api/emoji/day").get_json()
    assert len(day["puzzles"]) == 5 and all(len(p["options"]) == 6 for p in day["puzzles"])
    assert "title" not in day["puzzles"][0]                       # the answer stays on the server
    right = puzzles.BOOKS[puzzles.day_books(day["number"])[0]][0]
    wrong = next(o for o in day["puzzles"][0]["options"] if o != right)
    first = client.post("/api/emoji/guess", json={"n": day["number"], "card": 0, "tries": 0, "title": wrong}).get_json()
    assert first["right"] is False and first["clue"].startswith("first")
    second = client.post("/api/emoji/guess", json={"n": day["number"], "card": 0, "tries": 1, "title": wrong}).get_json()
    assert second["clue"].startswith("by ")
    win = client.post("/api/emoji/guess", json={"n": day["number"], "card": 0, "tries": 1, "title": right}).get_json()
    assert win["right"] and win["points"] == 2 and win["work_id"] == "OL1W"
    assert client.get("/api/emoji/day?n=99999").status_code == 400


def test_emoji_endless_mode(client, monkeypatch):
    import puzzles
    monkeypatch.setattr(puzzles, "search_book", lambda title, author: None)
    seen = list(range(len(puzzles.BOOKS) - 1))
    one = client.get("/api/emoji/next?seen=" + ",".join(map(str, seen))).get_json()
    assert one["index"] == len(puzzles.BOOKS) - 1 and one["left"] == 0 and len(one["options"]) == 6
    everything = ",".join(map(str, range(len(puzzles.BOOKS))))
    assert client.get("/api/emoji/next?seen=" + everything).get_json()["done"] is True
    right = puzzles.BOOKS[one["index"]][0]
    win = client.post("/api/emoji/guess", json={"index": one["index"], "tries": 0, "title": right}).get_json()
    assert win["right"] and win["points"] == 3
    assert client.post("/api/emoji/guess", json={"index": 99999, "title": "x"}).status_code == 400


def test_catalog_survives_broken_rows(tmp_path, monkeypatch):
    import gutenberg
    f = tmp_path / "pg_catalog.csv"
    f.write_text('Text#,Type,Issued,Title,Language,Authors\n'
                 '7256,Text,2005-01-01,The Gift of the Magi,en,"Henry, O., 1862-1910"\n'
                 '9999,Text,2005-01-01\n'
                 ',Text,2005-01-01,No Number,en,Someone\n'
                 '123,Text,2005-01-01,Broken Language,,Somebody\n', encoding="utf-8")
    monkeypatch.setattr(gutenberg, "CATALOG_FILE", str(f))
    gutenberg.catalog.clear()
    found = gutenberg.find_free_book("The Gift of the Magi", "O. Henry")
    assert found and found["id"] == 7256
    gutenberg.catalog.clear()


def test_about_counts_readers_this_month_and_today(client):
    client.get("/")
    page = client.get("/about").get_data(as_text=True)
    assert "readers this month" in page and "readers today" in page
