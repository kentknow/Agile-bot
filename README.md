# Agile Team Backlog & Communication Bot

Reads a Trello board and posts stand-up reminders and task updates to Webex.

## Setup (Linux, macOS or WSL)

    python3 -m venv .venv
    source .venv/bin/activate       # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env            # then fill in .env

## Use

    python -m pytest                 # tests, no accounts needed
    python bot.py standup --dry-run  # preview only
    python bot.py standup            # post to Webex
    python bot.py updates            # post changes since the last run
    python network_check.py          # NETCONF check only

The first `updates` run only saves a starting snapshot.

## Jenkins

Create a Pipeline job from this repository, add your `.env` as a "Secret file"
credential with the ID `agile-bot-env`, and run the job once so that Jenkins
picks up the triggers. Tests run on every push; the bot posts at 9:00 on weekdays.
