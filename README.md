# Ads, hype trains and followers in Moltorino chat

This repo also has a second plugin, [7TV emotes](#7tv-emotes-plugin), which you can install with or without this one.

A small Moltorino plugin. It listens to Streamer.bot (`ws://127.0.0.1:8080/`) and posts system
messages in your own channel's tab, which only you can see. Countdowns tick down in place:

- `Ad break in 4:37 · 90 seconds long · 3 snoozes left` (new line at 5 min and at 1 min)
- `Ad break running · 1:12 left`, then `Ad break over`. A snooze turns the warning into `Ad break snoozed`.
- `Hype train level 2 · 45% · 3:21 left` (new line per level), then `Hype train ended at level 2`

- `New Twitch follower: Ann` and `New Kick follower: Bob`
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
- `WARN_AT` at the top of `moltorino-bot/init.lua` sets which minutes get a warning.
- Hype train field names come from @streamerbot/client 2.0.2 types; not yet seen in a real payload. Without the
  expected fields the plugin only posts "Hype train started".
- Lines are replaced in place, so they scroll away with chat like any other message.
- Test: `python3 tests/test_plugin.py` (needs `pip install lupa`) runs the plugin in Lua 5.4 with a fake Moltorino API.
- Also run in the real Linux Moltorino 15.5.2 under Xvfb against `tests/mock_streamerbot.py` (2026-12-30);
  `screenshot.png` is from that run.

# 7TV emotes plugin

Adds, removes and renames 7TV emotes from chat, in the Twitch channel whose tab you type in:

- `/7tv add widepeepoHappy` adds the most used match. Put a new name after it to rename it: `/7tv add widepeepoHappy wide`
- `/7tv add <link or ID>` adds that exact emote
- `/7tv remove <name>`
- `/7tv rename <old name> <new name>`
- `/7tv search <name>` lists the five most used matches with links, so you can see them and add the one you want

Replies are only visible to you. It works in your own channel and in channels where you are a 7TV editor.

## Install

1. In Moltorino, open **Settings → Plugins**, tick **Enable plugins**, and click the **Plugins directory** link.
2. Unzip [`7tv-emotes.zip`](7tv-emotes.zip) into that folder, so you have `Plugins\7tv-emotes\init.lua`.
3. Restart Moltorino, go back to **Settings → Plugins** and enable **7TV emotes**. `/7tv search` works now; changing emotes needs step 4.
4. Get your 7TV token:
   1. Make a new bookmark in your browser, with this as its address:
      ```
      javascript:(()=>{const t=localStorage.getItem('7tv-token');if(!t){alert('Sign in to 7TV first');return}const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t]));a.download='token.txt';a.click()})()
      ```
   2. Sign in at [7tv.app](https://7tv.app) and click the bookmark there. It downloads `token.txt`.
   3. Move that file into `Plugins\7tv-emotes\data`.

`token.txt` works like a password for your 7TV account: don't share it, and don't leave a copy in Downloads. The plugin
only sends it to 7TV. When it expires, the plugin tells you; click the bookmark again and replace the file (no restart needed).

## Notes for later work

- Uses 7TV's v4 GraphQL API at `api.7tv.app`, the same one Moltorino `5af39aa` uses for its own 7TV settings.
- Plugins can't read Moltorino's saved 7TV token or show windows, which is why the token is in a file.
- Test: `python3 tests/test_7tv_emotes.py` (needs `pip install lupa`) runs the plugin against a fake 7TV.
