"""Runs moltorino-bot/init.lua in real Lua 5.4 against a fake Moltorino `c2` API and mock Streamer.bot
messages. Needs: pip install lupa.  Run: python3 test_plugin.py"""
import datetime, json, pathlib
from lupa.lua54 import LuaRuntime

SRC = (pathlib.Path(__file__).parent.parent / "moltorino-bot" / "init.lua").read_text(encoding="utf-8")

NOW = int(datetime.datetime(2026, 12, 30, 20, tzinfo=datetime.timezone.utc).timestamp() * 1000)
iso = lambda s: datetime.datetime.fromtimestamp(NOW / 1000 + s, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.0000000Z')

def start(channel_open=True):
    lua = LuaRuntime()
    def to_lua(v):
        if isinstance(v, dict): return lua.table_from({k: to_lua(x) for k, x in v.items()})
        if isinstance(v, list): return lua.table_from([to_lua(x) for x in v])
        return v
    def to_py(v):
        if hasattr(v, "items"):
            d = {k: to_py(x) for k, x in v.items()}
            return [d[i + 1] for i in range(len(d))] if d and all(isinstance(k, int) for k in d) else d
        return v
    class T: pass
    t = T(); t.chat, t.sent, t.sockets, t.timers, t.commands, t.logs = [], [], [], [], {}, []
    t.clock = NOW
    g = lua.globals()
    g.os = None; g.io = None  # Moltorino's sandbox has no os library
    g.py = lua.table_from(dict(
        parse=lambda s: to_lua(json.loads(s)), stringify=lambda v, *_: json.dumps(to_py(v)),
        chat=t.chat.append, send=t.sent.append, later=lambda f, ms: t.timers.append((t.clock + ms, f)),
        socket=lambda url, o: t.sockets.append((url, o)), command=t.commands.__setitem__,
        log=t.logs.append, open=channel_open, now=lambda: t.clock,
        iso=lambda s: int(datetime.datetime.fromisoformat(s[:19] + '+00:00').timestamp() * 1000),
        replace=lambda i, m: t.chat.__setitem__(i - 1, m)))
    lua.execute('''
      local py = py
      package.preload["chatterino.json"] = function() return { parse = py.parse, stringify = py.stringify } end
      -- chat is the list of visible lines; replace_message changes one in place
      local msgs = {}
      local chan = { is_valid = function() return true end,
        add_system_message = function(_, m) py.chat(m) end,
        add_message = function(_, m) msgs[#msgs + 1] = m; py.chat(m.message_text) end,
        replace_message = function(_, old, new)
          for i, m in ipairs(msgs) do if m == old then msgs[i] = new; py.replace(i, new.message_text) return end end
          error("replaced a message that is not in chat") end }
      local function dt(ms) return { to_unix_milliseconds = function() return ms end } end
      c2 = { LogLevel = { Warning = 1 }, later = py.later, log = function(_, m) py.log(m) end,
        MessageFlag = { System = 1, DoNotTriggerNotification = 2 }, Message = { new = function(m) return m end },
        DateTime = { current_utc = function() return dt(py.now()) end, from_iso_string = function(x) return dt(py.iso(x)) end },
        register_command = py.command,
        current_account = function() return { login = function() return "me" end } end,
        Channel = { by_name = function(n) assert(n == "me"); if py.open then return chan end end },
        WebSocket = { new = function(u, o) py.socket(u, o); return { send_text = function(_, d) py.send(d) end } end } }
      testctx = { channel = chan }''')
    lua.execute(SRC)
    t.recv = lambda m: t.sockets[-1][1].on_text(json.dumps(m))
    t.status = lambda name="/moltorinobot": (t.commands[name](g.testctx), t.chat.pop())[1]
    def run(seconds):  # advance the clock, firing timers in order
        end = t.clock + seconds * 1000
        while (due := [x for x in t.timers if x[0] <= end]):
            x = min(due, key=lambda x: x[0]); t.timers.remove(x); t.clock = x[0]; x[1]()
        t.clock = end
    t.run = run
    def open_channel(): g.py.open = True
    t.open_channel = open_channel
    return t

def upcoming(m, at, snoozes=3):
    return {"sbfeed": "UpcomingAd", "adLength": 90, "minutes": m, "snoozesLeft": snoozes, "nextAdAt": iso(at)}
wrapped = lambda p: {"timeStamp": "x", "event": {"source": "General", "type": "Custom"}, "data": {"data": json.dumps(p)}}
def train(kind, level=1, progress=0, goal=1000, expires=300, **over):
    d = {"level": level, "progress": progress, "goal": goal, "expires_at": iso(expires)}
    return {"event": {"source": "Twitch", "type": "HypeTrain" + kind}, "data": over.get("data", d)}
polls = lambda t: sum(json.loads(s)["request"] == "DoAction" for s in t.sent)

# connecting, status, reconnecting
t = start()
assert t.sockets[0][0] == "ws://127.0.0.1:8080/" and "connecting" in t.status() and not t.chat
t.recv({"request": "Hello", "info": {}})
sub = json.loads(t.sent[0]); assert sub["request"] == "Subscribe" and sub["events"]["General"] == ["Custom"], sub
assert t.chat == ["Moltorino.bot: connected to Streamer.bot"]
assert t.status() == "Moltorino.bot: connected to Streamer.bot. Warnings appear in me's chat."
assert set(t.commands) == {"/moltorinobot", "/sbot", "/streamerbot"}
assert t.status("/sbot") == t.status("/streamerbot") == t.status()
t.sockets[-1][1].on_close(); assert "not connected" in t.status()
lost = "Moltorino.bot: not connected to Streamer.bot (retrying every 5 seconds)"
t.run(5); assert len(t.sockets) == 2
t.sockets[-1][1].on_close(); t.run(5); assert t.chat[1:] == [lost]  # said once, not on every retry
t.recv({"request": "Hello"}); assert t.chat[1:] == [lost, "Moltorino.bot: connected to Streamer.bot"]
t.recv({"request": "Hello", "authentication": {"salt": "a", "challenge": "b"}}); assert "password" in t.status()

# an ad from the first warning to the end
t = start()
t.recv(upcoming(5, 300))
assert t.chat == ["Ad break in 5:00 · 90 seconds long · 3 snoozes left"]
t.run(75); assert t.chat == ["Ad break in 3:45 · 90 seconds long · 3 snoozes left"]
for m in (4, 3, 2): t.recv(upcoming(m, 300))
t.recv({"event": {"source": "Twitch", "type": "UpcomingAd"}, "data": {}})  # native, empty
t.recv(wrapped({"other": 1})); t.recv({"event": {"source": "General", "type": "Custom"}, "data": {"data": "not json"}})
assert len(t.chat) == 1
t.run(165); t.recv(wrapped(upcoming(1, 300, snoozes=1))); t.run(1)
five = "Ad break in 5 minutes · 90 seconds long · 3 snoozes left"
assert t.chat == [five, "Ad break in 0:59 · 90 seconds long · 1 snooze left"], t.chat
t.run(60); n = polls(t); t.run(60); assert polls(t) == n > 0  # snooze polling stops with the countdown
t.recv({"sbfeed": "AdRun", "adLength": 90, "adScheduled": True}); t.run(30)
one = "Ad break in 1 minute · 90 seconds long · 1 snooze left"
assert t.chat == [five, one, "Ad break running · 1:00 left"], t.chat
t.run(61); assert t.chat == [five, one, "Ad break over"] and not t.timers

# snoozed
t = start(); t.recv(upcoming(5, 300)); t.run(20)
t.recv(wrapped({"sbfeed": "AdSchedule", "snoozeCount": 3})); assert "Ad break in 4:40" in t.chat[0]
t.recv(wrapped({"sbfeed": "AdSchedule", "snoozeCount": 2})); t.run(400)
assert t.chat == ["Ad break snoozed · 2 snoozes left"] and not t.timers

# hype train, with an ad countdown running at the same time
t = start(); t.recv(upcoming(5, 300)); t.recv(train("Start", progress=250))
assert t.chat[1] == "Hype train level 1 · 25% · 5:00 left", t.chat
t.run(10); t.recv(train("Update", progress=999)); assert t.chat[1] == "Hype train level 1 · 99% · 4:50 left"
t.recv(train("Update", level=2, progress=100, goal=2000, expires=310))  # either order, no double line
t.recv(train("LevelUp", level=2, progress=100, goal=2000, expires=310)); t.run(1)
assert t.chat[1:] == ["Hype train reached level 1", "Hype train level 2 · 5% · 4:59 left"], t.chat
assert t.chat[0].startswith("Ad break in 4:49")
t.run(300); assert t.chat[2] == "Hype train reached level 2"
t.recv(train("End", data={"level": 2})); assert t.chat[1:] == ["Hype train reached level 1", "Hype train ended at level 2"]
t.recv(train("Start", data={})); assert t.chat[-1] == "Hype train started"  # no details sent
t.recv(train("End", data={})); assert len(t.chat) == 4

# follows: documented Twitch and Kick payloads, the client library's Twitch one, and an empty one
t = start(); follow = lambda source, d: t.recv({"event": {"source": source, "type": "Follow"}, "data": d})
follow("Twitch", {"targetUser": {"id": "1", "login": "ann", "name": "Ann"}, "followedAt": "x"}); t.run(11)
follow("Kick", {"user": {"id": "1", "login": "bob", "name": "Bob"}, "timestamp": "x"}); t.run(11)
follow("Twitch", {"user_id": "1", "user_login": "cat", "user_name": "Cat"}); t.run(11); follow("Twitch", {})
assert t.chat == ["New Twitch follower: Ann", "New Kick follower: Bob", "New Twitch follower: Cat", "New Twitch follower"], t.chat

# follows within 10 seconds of each other share a line per platform, even with other lines posted in between
t = start(); follow("Twitch", {"user_name": "Ann"}); t.run(8); follow("Twitch", {"user_name": "Cat"})
assert t.chat == ["2 new Twitch followers: Ann, Cat"], t.chat
follow("Kick", {"user": {"name": "Bob"}}); t.run(8); follow("Twitch", {}); follow("Kick", {"user": {"name": "Eve"}})
both = ["3 new Twitch followers: Ann, Cat, someone", "2 new Kick followers: Bob, Eve"]
assert t.chat == both, t.chat
t.run(8); follow("Kick", {"user": {"name": "Gus"}}); t.run(3)  # a Kick follow doesn't keep the Twitch line going
follow("Twitch", {"user_name": "Dan"})
assert t.chat == [both[0], "3 new Kick followers: Bob, Eve, Gus", "New Twitch follower: Dan"], t.chat

# only the latest 5 names are shown on each line, and the count keeps going
t = start(); follow("Kick", {"user": {"name": "Bob"}})
for i in range(1, 6): follow("Twitch", {"user_name": f"T{i}"})
assert t.chat == ["New Kick follower: Bob", "5 new Twitch followers: T1, T2, T3, T4, T5"], t.chat
for i in range(6, 301): follow("Twitch", {"user_name": f"T{i}"})
assert t.chat == ["New Kick follower: Bob", "300 new Twitch followers, latest 5: T296, T297, T298, T299, T300"], t.chat

# connected before the channel's tab is open: the status waits for it
t = start(channel_open=False); t.recv({"request": "Hello"}); t.run(3); assert not t.chat
t.open_channel(); t.run(5); assert t.chat == ["Moltorino.bot: connected to Streamer.bot"] and not t.timers

# own channel not open
t = start(channel_open=False); t.recv(upcoming(5, 300)); t.recv(train("Start")); assert not t.chat and len(t.logs) == 2
assert "not open" in t.status()
print("all passed")
