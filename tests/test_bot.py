from datetime import datetime, timezone
from unittest.mock import patch

import bot
from network_check import NS, parse_router, summarize

NOW = datetime(2026, 1, 10, tzinfo=timezone.utc)


def card(**kw):
    return {"id": "1", "name": "Login", "list": "Doing", "owners": ["Ana"],
            "due": None, "done": False, **kw}


def test_backlog_joins_lists_and_members():
    replies = [[{"id": "m1", "fullName": "Ana"}],
               [{"name": "To Do", "cards": [
                   {"id": "1", "name": "Login", "idMembers": ["m1"], "due": None}]}]]
    with patch("bot.trello_get", side_effect=replies):
        assert bot.get_backlog("b") == [card(list="To Do")]


def test_standup_flags_overdue_card():
    text = bot.format_standup([card(due="2026-01-09T00:00:00.000Z")], NOW)
    assert "- Login (Ana) **OVERDUE**" in text


def test_completed_card_is_not_overdue():
    assert not bot.is_overdue(card(due="2026-01-09T00:00:00.000Z", done=True), NOW)


def test_changes():
    old = {"1": {"name": "A", "list": "To Do"}, "2": {"name": "B", "list": "Done"}}
    new = {"1": {"name": "A", "list": "Doing"}, "3": {"name": "C", "list": "To Do"}}
    assert bot.find_changes(old, new) == [
        "Moved: A (To Do to Doing)", "Added: C (To Do)", "Removed: B"]


def test_webex_post(monkeypatch):
    monkeypatch.setenv("WEBEX_BOT_TOKEN", "t")
    monkeypatch.setenv("WEBEX_ROOM_ID", "r")
    with patch("bot.requests.post") as post:
        bot.post_to_webex("hi")
    assert post.call_args.kwargs["json"] == {"roomId": "r", "markdown": "hi"}


def test_router_status():
    xml = (f'<data><router xmlns="{NS}"><hostname>R1</hostname>'
           "<port><name>ge1</name><enabled>true</enabled></port>"
           "<port><name>ge2</name><enabled>false</enabled></port>"
           "</router></data>")
    assert summarize(*parse_router(xml)) == (
        "R1 reachable, 1 of 2 ports enabled (off: ge2)")


def test_standup_survives_a_dead_router(monkeypatch):
    monkeypatch.setenv("NETCONF_HOST", "127.0.0.1")
    with patch("network_check.get_status", side_effect=OSError):
        assert bot.device_status() == "device check failed (OSError)"

def test_progress_counts_done_list_and_ticked_cards():
    cards = [card(list="Done"), card(done=True), card()]
    assert bot.format_progress(cards) == (
        "**Sprint progress:** 2 of 3 tasks done (67%)")


def test_card_in_done_list_is_not_overdue():
    assert not bot.is_overdue(card(due="2026-01-09T00:00:00.000Z", list="Done"), NOW)


def test_standup_works_with_an_empty_board():
    assert "Sprint progress" not in bot.format_standup([], NOW)