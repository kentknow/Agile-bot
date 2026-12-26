from datetime import datetime, timezone
from unittest.mock import patch

import bot
from network_check import NS, parse_hostname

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


def test_parse_hostname():
    xml = f'<data><native xmlns="{NS}"><hostname>Cat8K</hostname></native></data>'
    assert parse_hostname(xml) == "Cat8K"
