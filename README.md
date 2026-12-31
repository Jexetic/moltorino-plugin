# Ads, hype trains and followers in Moltorino chat

A small Moltorino plugin. It listens to Streamer.bot (`ws://127.0.0.1:8080/`) and posts system
messages in your own channel's tab, which only you can see. Countdowns tick down in place:

- `Ad break in 4:37 · 90 seconds long · 3 snoozes left` (new line at 5 min and at 1 min)
- `Ad break running · 1:12 left`, then `Ad break over`. A snooze turns the warning into `Ad break snoozed`.
- `Hype train level 2 · 45% · 3:21 left` (new line per level), then `Hype train ended at level 2`

- `New Twitch follower: Ann` and `New Kick follower: Bob`
- `Ad warnings: connected to Streamer.bot` when Moltorino starts, and again whenever the connection drops or returns.

## Install

1. In Moltorino, open **Settings → Plugins**, tick **Enable plugins**, and click the **Plugins directory** link.
2. Unzip [`ad-warnings.zip`](moltorino-ad-warnings/ad-warnings.zip) into that folder, so you have `Plugins\ad-warnings\init.lua`.
3. Restart Moltorino, go back to **Settings → Plugins** and enable **Ad warnings**.
4. Your chat should show `Ad warnings: connected to Streamer.bot`. If nothing appears, type `/adwarnings` in any chat to see why.

## What it needs

- The Streamer.bot actions **Feed: upcoming ad**, **Feed: ad started** and **Feed: ad schedule** (notices snoozes)
  from [moltorino-ad-warnings/streamerbot/SETUP.md](moltorino-ad-warnings/streamerbot/SETUP.md). Hype trains and follows need no action.
- Moltorino signed in as your streaming account, with your own channel open in a tab.
- No password on Streamer.bot's WebSocket server.

## Notes for later work

- Checked against Moltorino source `5af39aa` (2026-12-21): a Chatterino7 fork, plugins compiled in by default but
  off in settings; `ws://` is accepted with the Network permission; no `os` library in the sandbox.
- `WARN_AT` at the top of `moltorino-ad-warnings/ad-warnings/init.lua` sets which minutes get a warning.
- Hype train field names come from @streamerbot/client 2.0.2 types; not yet seen in a real payload. Without the
  expected fields the plugin only posts "Hype train started".
- Lines are replaced in place, so they scroll away with chat like any other message.
- Test: `python3 moltorino-ad-warnings/tests/test_plugin.py` (needs `pip install lupa`) runs the plugin in Lua 5.4 with a fake Moltorino API.
- Also run in the real Linux Moltorino 15.5.2 under Xvfb against `moltorino-ad-warnings/tests/mock_streamerbot.py` (2026-12-30);
  `moltorino-ad-warnings/screenshot.png` is from that run.
