"""The research: cover colors, the color-only judge, and the statistics"""
import csv
import os

import app as site
import research

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows():
    with open(os.path.join(BASE, "research_covers.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_dataset_has_150_covers_per_genre_and_no_duplicates():
    data = rows()
    assert len(data) == 1200
    for genre in research.GENRES:
        assert sum(1 for r in data if r["genre"] == genre) == 150
    assert len({(r["genre"], r["cover_id"]) for r in data}) == len(data)


def test_features_are_numbers_between_minus_one_and_one():
    for row in rows()[:50]:
        values = research.features(row)
        assert len(values) == 9
        assert all(-1 <= v <= 1 for v in values)


def test_judge_beats_random_guessing():
    accuracy, per_genre = research.judge_test(rows())
    assert accuracy > 1 / len(research.GENRES)
    assert set(per_genre) == set(research.GENRES)


def test_describe_black_and_white():
    assert research.describe(["#000000"])[0] == 0
    assert research.describe(["#ffffff"])[0] == 255


def test_wilson_interval():
    assert site.wilson(0, 0) == (None, None)
    low, high = site.wilson(5, 10)
    assert low < 50 < high
    assert (low, high) == (24, 76)
    # more data, narrower interval
    low2, high2 = site.wilson(500, 1000)
    assert high2 - low2 < high - low
