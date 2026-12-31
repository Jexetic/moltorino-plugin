# Ads, hype trains and followers in Moltorino chat

A small Moltorino plugin. It listens to Streamer.bot (`ws://127.0.0.1:8080/`) and posts system
messages in your own channel's tab, which only you can see. Countdowns tick down in place:

- `Ad break in 4:37 · 90 seconds long · 3 snoozes left` (new line at 5 min and at 1 min)
- `Ad break running · 1:12 left`, then `Ad break over`. A snooze turns the warning into `Ad break snoozed`.
- `Hype train level 2 · 45% · 3:21 left` (new line per level), then `Hype train ended at level 2`

- `New Twitch follower: Ann` and `New Kick follower: Bob`. Follows within 10 seconds of the last one share a line:
  `3 new followers · Twitch: Ann, Cat · Kick: Bob`. Past 5, the count goes on and only the latest names show:
  `12 new followers, latest 5 · Twitch: Dan, Eve, Fay · Kick: Gus, Hal`
- `Moltorino.bot: connected to Streamer.bot` when Moltorino starts, and again whenever the connection drops or returns.

## Install

1. In Moltorino, open **Settings → Plugins**, tick **Enable plugins**, and click the **Plugins directory** link.
2. Unzip [`moltorino-bot.zip`](moltorino-bot.zip) into that folder, so you have `Plugins\moltorino-bot\init.lua`.
3. If you had the old **Ad warnings** version, delete `Plugins\ad-warnings`, or every line will post twice.
4. Restart Moltorino, go back to **Settings → Plugins** and enable **Moltorino.bot**.
5. Your chat should show `Moltorino.bot: connected to Streamer.bot`. If nothing appears, type `/moltorinobot`, `/sbot` or `/streamerbot` in any chat to see why.

## What it needs

- The Streamer.bot actions **Feed: upcoming ad**, **Feed: ad started** and **Feed: ad schedule** (notices snoozes)
  from [streamerbot/SETUP.md](streamerbot/SETUP.md). Hype trains and follows need no action.
- Moltorino signed in as your streaming account, with your own channel open in a tab.
- No password on Streamer.bot's WebSocket server.

## Notes for later work

- Checked against Moltorino source `5af39aa` (2026-12-21): a Chatterino7 fork, plugins compiled in by default but
  off in settings; `ws://` is accepted with the Network permission; no `os` library in the sandbox.
- `WARN_AT` at the top of `moltorino-bot/init.lua` sets which minutes get a warning, and `FOLLOW_GAP` how close together follows must be to share a line. `FOLLOW_NAMES` is how many names that line shows.
- Hype train field names come from @streamerbot/client 2.0.2 types; not yet seen in a real payload. Without the
  expected fields the plugin only posts "Hype train started".
- Lines are replaced in place, so they scroll away with chat like any other message.
- Test: `python3 tests/test_plugin.py` (needs `pip install lupa`) runs the plugin in Lua 5.4 with a fake Moltorino API.
- Also run in the real Linux Moltorino 15.5.2 under Xvfb against `tests/mock_streamerbot.py` (2026-12-30);
  `screenshot.png` is from that run.
