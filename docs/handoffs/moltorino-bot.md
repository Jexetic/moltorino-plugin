# Moltorino.bot: state and notes

Written 2026-12-31 20:15 UTC at `main` b651ba2.

## Done

- Renamed from "Ad warnings" to Moltorino.bot, with the commands `/moltorinobot`, `/sbot` and `/streamerbot` (pull request 1).
- Follows in quick succession share one updating line per platform (pull request 2).

## In progress

- The `7tv-emotes` branch adds a second plugin, `/7tv`. It has no pull request and lacks the changes from pull request 2.

## Next steps

1. Run the current plugin in the real Moltorino app. The last real run was on 2026-12-30, before the rename, the new
   commands and the combined follower lines. `tests/mock_streamerbot.py` sends no follows yet, so add some for this.
2. Check hype train field names against a real payload. They come from Streamer.bot's client library.
3. Merge `main` into `7tv-emotes`, then decide whether to open a pull request for it.

## Decisions

- Twitch and Kick followers stay on separate lines, each with its own count and timing.
- A follower line shows only the latest names, while its count keeps going.
- The 10 second gap (`FOLLOW_GAP`) and 5 names (`FOLLOW_NAMES`) are starting values, not yet tried on a live stream.

## Gotchas

- With the old `Plugins\ad-warnings` folder still installed and enabled, every line posts twice.
- `info.json` still says version 1.3.0. It was not raised for the rename, the commands or the follower lines. Builds since then look the same by version.
- Another plugin or a custom command could already use `/sbot` or `/streamerbot`. This has not been checked in the app.
- In the tests, lupa may give a new Python wrapper each time a Lua function crosses over, so compare what functions
  do, not the functions themselves.
