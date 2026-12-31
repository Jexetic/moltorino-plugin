# Moltorino.bot plugin

A Lua plugin for Moltorino (a Chatterino7 fork). It listens to Streamer.bot on `ws://127.0.0.1:8080/` and posts ads,
hype trains and new followers as system messages in the streamer's own chat. `README.md` covers features and install.

Read `docs/handoffs/moltorino-bot.md` for current state, decisions and next steps, and update it when they change.

## Layout

- `moltorino-bot/`: the plugin (`init.lua`, `info.json`)
- `moltorino-bot.zip`: what users download, committed, built from that folder
- `streamerbot/`: the Streamer.bot actions, their import string and `SETUP.md`
- `tests/test_plugin.py`: the test suite
- `tests/mock_streamerbot.py`: a fake Streamer.bot for trying the plugin in the real app (needs `pip install websockets`)

## Test

```bash
pip install lupa
```

```bash
python3 tests/test_plugin.py
```

It prints `all passed`. It fakes the Moltorino API, so a pass doesn't prove the plugin works in the real app.

## Rules

- After any change in `moltorino-bot/`, rebuild the zip from the repo root and commit it with the change. No test checks this:

  ```bash
  rm -f moltorino-bot.zip && zip -X moltorino-bot.zip moltorino-bot/info.json moltorino-bot/init.lua
  ```

- Run the tests before committing, and commit only if they pass.
- When chat messages, commands or settings change, update the README and the tests too.
- After changing C# in `streamerbot/`, rebuild the import string (command in `SETUP.md`) and paste it into `SETUP.md`,
  which holds a second copy. IDs are random, so the string differs on every build.
- Don't rename the action `Feed: ad schedule`: the plugin runs it by name.
- Don't rename the `moltorino-bot` folder: Moltorino uses it as the plugin's ID, so users would have to enable it again.

## Moltorino's plugin API

- No `os` library in the sandbox. Use `c2.DateTime` for time and `c2.later` for timers.
- To update a line in place, post it with `post()` and change it with `set_text()`. `add_system_message` doesn't return
  the message, so its lines can't be changed.
- Keep a reference to the WebSocket, or it closes when it is garbage collected.
