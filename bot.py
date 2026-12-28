"""Agile Team Backlog & Communication Bot (Trello -> Webex).

python bot.py standup            post the stand-up reminder and backlog
python bot.py updates            post cards added, moved or removed since last run
python bot.py standup --dry-run  print the message instead of posting it
"""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

TRELLO = "https://api.trello.com/1"
WEBEX = "https://webexapis.com/v1/messages"
STATE_FILE = Path("state.json")


def trello_get(path, **params):
    # Sent as a header so the secrets never appear in a URL or a log.
    auth = 'OAuth oauth_consumer_key="{}", oauth_token="{}"'.format(
        os.environ["TRELLO_KEY"], os.environ["TRELLO_TOKEN"])
    reply = requests.get(f"{TRELLO}{path}", params=params,
                         headers={"Authorization": auth}, timeout=15)
    reply.raise_for_status()
    return reply.json()


def get_backlog(board_id):
    """Return a flat list of cards: id, name, list, owners, due."""
    members = {m["id"]: m["fullName"]
               for m in trello_get(f"/boards/{board_id}/members")}
    lists = trello_get(f"/boards/{board_id}/lists", cards="open")
    return [{"id": c["id"], "name": c["name"], "list": lst["name"],
             "owners": [members.get(i, "Unknown") for i in c["idMembers"]],
             "due": c["due"], "done": c.get("dueComplete", False)}
            for lst in lists for c in lst["cards"]]


def is_done(card):
    """A card is finished if its box is ticked or it is in the Done list."""
    return card["done"] or card["list"] == "Done"


def is_overdue(card, now):
    if not card["due"] or is_done(card):
        return False
    return datetime.fromisoformat(card["due"].replace("Z", "+00:00")) < now


def format_progress(cards):
    done = sum(is_done(card) for card in cards)
    percent = round(100 * done / len(cards))
    return f"**Sprint progress:** {done} of {len(cards)} tasks done ({percent}%)"


def format_standup(cards, now, device=None):
    lines = ["## Daily stand-up", "",
             "1. What did you finish yesterday?",
             "2. What will you do today?",
             "3. Is anything blocking you?"]
    if cards:
        lines += ["", format_progress(cards)]
    groups = {}
    for card in cards:
        groups.setdefault(card["list"], []).append(card)
    for name, group in groups.items():
        lines += ["", f"**{name} ({len(group)})**", ""]
        for card in group:
            owners = ", ".join(card["owners"]) or "unassigned"
            flag = " **OVERDUE**" if is_overdue(card, now) else ""
            lines.append(f"- {card['name']} ({owners}){flag}")
    if device:
        lines += ["", f"**Lab network:** {device}"]
    return "\n".join(lines)


def find_changes(old, new):
    """Compare two {card id: {name, list}} snapshots."""
    changes = []
    for cid, card in new.items():
        if cid not in old:
            changes.append(f"Added: {card['name']} ({card['list']})")
        elif old[cid]["list"] != card["list"]:
            changes.append(
                f"Moved: {card['name']} ({old[cid]['list']} to {card['list']})")
    changes += [f"Removed: {c['name']}" for i, c in old.items() if i not in new]
    return changes


def post_to_webex(markdown):
    reply = requests.post(
        WEBEX, timeout=15,
        headers={"Authorization": f"Bearer {os.environ['WEBEX_BOT_TOKEN']}"},
        json={"roomId": os.environ["WEBEX_ROOM_ID"], "markdown": markdown})
    reply.raise_for_status()


def device_status():
    """One line about the lab router, or None if no device is configured."""
    if not os.getenv("NETCONF_HOST"):
        return None
    try:
        from network_check import get_status
        return get_status()
    except Exception as err:  # a lab outage must not stop the stand-up
        return f"device check failed ({type(err).__name__})"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["standup", "updates"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    load_dotenv()

    cards = get_backlog(os.environ["TRELLO_BOARD_ID"])
    snapshot = None
    if args.command == "standup":
        message = format_standup(cards, datetime.now(timezone.utc),
                                 device_status())
    else:
        snapshot = {c["id"]: {"name": c["name"], "list": c["list"]}
                    for c in cards}
        if STATE_FILE.exists():
            changes = find_changes(json.loads(STATE_FILE.read_text()), snapshot)
            message = "\n".join(["**Task updates**", ""] +
                                [f"- {c}" for c in changes]) if changes else ""
        else:
            message = ""
            print("First run: saving a starting snapshot.")

    if args.dry_run:
        print(message or "Nothing to post.")
        return
    if message:
        post_to_webex(message)
        print("Posted to Webex.")
    else:
        print("Nothing to post.")
    if snapshot is not None:  # saved only after a successful post
        STATE_FILE.write_text(json.dumps(snapshot))


if __name__ == "__main__":
    main()
