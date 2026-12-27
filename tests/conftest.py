import os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import pytest


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    monkeypatch.setenv("ANUBHAV_DB", str(tmp_path / "t.db"))
    for k in ("ANUBHAV_USE_CLAUDE", "ANUBHAV_DESK_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("ANUBHAV_LOCAL_AI", "0")
    from anubhav import store
    store.setup()


@pytest.fixture
def client():
    from anubhav.server import create_app
    c = create_app().test_client()
    c.get("/")
    return c


@pytest.fixture
def meena():
    from anubhav import bot
    def talk(*lines, fid="meena"):
        out = []
        for l in lines: out = bot.reply(fid, l)
        return out
    talk("hi", "English", "tiffin", "Fairlands", "20000", "yes", "yes", "skip")
    return talk


@pytest.fixture
def app():
    from anubhav.server import create_app
    return create_app()
