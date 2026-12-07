# Shared setup for the tests: the site runs with an empty database in a temp
# folder and never goes to the internet, so the tests are fast and repeatable.
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as site  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(site, "NOTES_DB", str(tmp_path / "notes.db"))
    # the home page asks Open Library for covers; the tests don't need them
    monkeypatch.setattr(site, "get_shelf", lambda ids: [])
    site.app.config["TESTING"] = True
    return site.app.test_client()
