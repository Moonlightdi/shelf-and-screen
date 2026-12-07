"""Library cards: create, open on another device, save, and keep strangers out"""
import cards


def test_new_card_has_a_readable_number(client):
    code = client.post("/api/card", json={"data": {"shelf": "[]"}}).get_json()["code"]
    assert cards.clean_code(code) == code
    assert code.startswith("MOON-") and len(code) == 14
    assert not set(code[5:].replace("-", "")) & set("01OIL")


def test_card_opens_on_another_device_and_saves(client):
    code = client.post("/api/card", json={"data": {"shelf": '[{"id": "OL1W"}]'}}).get_json()["code"]
    # typed by hand on a phone, in small letters and without dashes
    opened = client.get("/api/card/" + code.lower().replace("-", " ")).get_json()
    assert opened["data"]["shelf"] == '[{"id": "OL1W"}]'
    assert client.put("/api/card/" + code, json={"data": {"shelf": "[]"}}).status_code == 200
    assert client.get("/api/card/" + code).get_json()["data"]["shelf"] == "[]"


def test_unknown_card_is_404_and_guessing_gets_blocked(client):
    cards.wrong_tries.clear()
    for _ in range(cards.TRIES_PER_HOUR):
        assert client.get("/api/card/MOON-AAAA-AAAA").status_code == 404
    assert client.get("/api/card/MOON-AAAA-AAAA").status_code == 429
    cards.wrong_tries.clear()


def test_too_much_data_is_refused(client):
    huge = {"shelf": "x" * (cards.MAX_SIZE + 1)}
    assert client.post("/api/card", json={"data": huge}).status_code == 400


def test_card_page_opens(client):
    assert client.get("/card").status_code == 200
