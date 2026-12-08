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
