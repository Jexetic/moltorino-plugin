"""Runs 7tv-emotes/init.lua in real Lua 5.4 against a fake Moltorino `c2` API and a fake 7TV.
Needs: pip install lupa.  Run: python3 test_7tv_emotes.py"""
import json, pathlib
from lupa.lua54 import LuaRuntime

SRC = (pathlib.Path(__file__).parent.parent / "7tv-emotes" / "init.lua").read_bytes()
TOP, OTHER, HEX = "01GF1Y2Q5G0000BGNJSP34TQRD", "01GCWBQSQG0003A7ECGBKF860S", "60ae7316f7c927fad14e6ca2"
NULL = object()  # Moltorino parses null to a light userdata, which Lua counts as true

def emote(id, name="widepeepoHappy", owner="someone", uses=56462):
    return {"id": id, "defaultName": name, "channels": {"totalCount": uses},
            "owner": {"mainConnection": {"platformDisplayName": owner}} if owner else None}

class SevenTV:
    """Answers like api.7tv.app and keeps the channel's emotes in `set` ({name: id})."""
    def __init__(self):
        self.set, self.calls, self.results = {"catJAM": HEX}, [], [emote(TOP), emote(OTHER, uses=1974)]
        self.has_set, self.error, self.fail, self.filler = True, None, None, 0
    def __call__(self, url, headers, payload):
        assert url == "https://api.7tv.app/v4/gql" and headers["Content-Type"] == "application/json"
        body = json.loads(payload); q, v = body["query"], body["variables"]
        self.calls.append((q, v, headers.get("Authorization")))
        if self.fail: return self.fail
        if self.error and q.startswith("mutation"):
            return 200, {"data": None, "errors": [{"message": self.error}]}
        data = {}
        if "userByConnection" in q:
            assert v["channel"] == "123"
            data["users"] = {"userByConnection": {"style": {"activeEmoteSet": {"id": "SET"} if self.has_set else None}}}
        if "search(" in q: data["emotes"] = {"search": {"items": self.results}}
        if "emote(id: $emote)" in q:
            data["emotes"] = {"emote": next((e for e in self.results if e["id"] == v["emote"]), None)}
        if "emotes(page" in q:
            every = [{"id": "x", "alias": f"filler{i}"} for i in range(self.filler)] + [{"id": i, "alias": n} for n, i in self.set.items()]
            data["emoteSets"] = {"emoteSet": {"emotes": {"pageCount": -(-len(every) // 1000), "items": every[(v["page"] - 1) * 1000:][:1000]}}}
        if q.startswith("mutation"):
            assert v["set"] == "SET"; e = v["emote"]
            if "addEmote" in q: self.set[e.get("alias") or "widepeepoHappy"] = e["emoteId"]
            elif "removeEmote" in q: assert self.set.pop(e["alias"]) == e["emoteId"]
            else: self.set[v["name"]] = self.set.pop(e["alias"])
            data["emoteSets"] = {"emoteSet": {}}
        return 200, {"data": data}

def start(server, token="tok.en", channel_type=2, twitch_id="123", stays_open=True):
    lua = LuaRuntime(encoding="utf-8")
    def to_lua(v):
        if v is None: return NULL
        if isinstance(v, dict): return lua.table_from({k: to_lua(x) for k, x in v.items()})
        if isinstance(v, list): return lua.table_from([to_lua(x) for x in v])
        return v
    def to_py(v): return {k: to_py(x) for k, x in v.items()} if hasattr(v, "items") else v
    chat, commands, opened = [], {}, []
    def send(url, headers, payload):
        status, body = server(url, dict(headers.items()), payload)
        return status, json.dumps(body) if not isinstance(body, str) else body
    g = lua.globals(); g.os = None
    g.py = lua.table_from(dict(parse=lambda s: to_lua(json.loads(s)), stringify=lambda v: json.dumps(to_py(v)), null=NULL,
        chat=chat.append, command=commands.__setitem__, send=send, opened=opened.append,
        token=token, type=channel_type, id=twitch_id, stays_open=stays_open))
    lua.execute('''
      local py = py
      package.preload["chatterino.json"] = function() return { parse = py.parse, stringify = py.stringify, null = py.null } end
      io = { open = function(name) py.opened(name); if not py.token then return nil, "no such file" end
        return { read = function() return py.token end, close = function() end } end }
      local closed = false
      c2 = { HTTPMethod = { Post = 1 }, ChannelType = { Twitch = 2 }, register_command = py.command,
        HTTPRequest = { create = function(_, url)
          local r, headers = {}, {}
          function r:set_timeout() end
          function r:set_header(k, v) headers[k] = v end
          function r:set_payload(p) self.payload = p end
          function r:on_success(f) self.ok = f end
          function r:on_error(f) self.err = f end
          function r:execute()
            local sent = py.send(url, headers, self.payload)
            local status, body = sent[0], sent[1]
            if status == py.none then status = nil end
            if not py.stays_open then closed = true end
            local res = { status = function() return status end, data = function() return body end, error = function() return body end }
            if status == 200 then self.ok(res) else self.err(res) end
          end
          return r end } }
      testchan = { is_valid = function() return not closed end, get_type = function() return py.type end,
        get_twitch_id = function() return py.id end, get_name = function() return "me" end,
        add_system_message = function(_, m) assert(not closed); py.chat(m) end }''')
    lua.execute(SRC.decode("utf-8"))
    def run(text):
        chat.clear(); opened.clear()
        commands["/7tv"](lua.table_from({"channel": g.testchan, "words": lua.table_from(text.split())}))
        assert "tok.en" not in "".join(chat)
        return list(chat)
    run.opened = opened
    return run

# add by name takes the top result; mutations carry the token
s = SevenTV(); run = start(s)
assert run("/7tv add widepeepoHappy") == ["7TV: added widepeepoHappy by someone · used in 56462 channels"]
assert s.set["widepeepoHappy"] == TOP and s.calls[-1][2] == "Bearer tok.en"
# with a new name, by link and by old and new style ID
assert run("/7tv add widepeepoHappy wide")[0].endswith("· as wide") and s.set["wide"] == TOP
run(f"/7tv add https://7tv.app/emotes/{OTHER} other"); assert s.set["other"] == OTHER
run(f"/7tv add {OTHER} other2"); assert s.set["other2"] == OTHER
s.results.append(emote(HEX, "catJAM", owner=None)); assert "by unknown" in run(f"/7tv add {HEX} cat")[0]
# nothing found, by name or by ID (null)
before = dict(s.set); s.results = []
assert run("/7tv add nope") == ["7TV: no emote found for nope"] and run(f"/7tv add {TOP}") == [f"7TV: no emote found for {TOP}"]
assert run("/7tv search nope") == ["7TV: no emote found for nope"] and s.set == before

# rename, remove, and the undo that remove prints
s = SevenTV(); run = start(s)
assert run("/7tv rename catJAM cat") == ["7TV: renamed catJAM to cat"] and s.set == {"cat": HEX}
assert "capital letters matter" in run("/7tv remove CAT")[0] and s.set == {"cat": HEX}
s.results = [emote(HEX, "catJAM")]
undo = run("/7tv remove cat")[0].split("undo with ")[1]; assert s.set == {}
run(undo); assert s.set == {"cat": HEX}
s.filler = 1500; run("/7tv remove cat"); assert s.set == {}  # on the second page

# search needs no token and sends none, even if there is one
s = SevenTV(); run = start(s)
out = run("/7tv search widepeepoHappy")
assert len(out) == 2 and out[0].endswith("https://7tv.app/emotes/" + TOP) and s.calls[-1][2] is None and run.opened == []

# errors: 7TV's own message, expired token, offline, odd answers, no set
s = SevenTV(); run = start(s); s.error = "LACKING_PRIVILEGES you cannot edit this set"
assert run("/7tv add widepeepoHappy") == ["7TV: that didn't work: " + s.error]
s.fail = (401, "{}"); assert "expired" in run("/7tv remove catJAM")[0]
s.fail = (None, "TimeoutError"); assert run("/7tv remove catJAM") == ["7TV: couldn't reach 7TV (TimeoutError)"]
s.fail = (200, "<html>"); assert "doesn't understand" in run("/7tv add x")[0]
s.fail = None; s.has_set = False
assert run("/7tv add x") == ["7TV: me has no active 7TV emote set"] == run("/7tv remove catJAM")

# token file: missing, empty, and saved by Notepad with a BOM, "Bearer" and quotes
for t in (None, " \r\n"):
    s = SevenTV(); assert "no token yet" in start(s, token=t)("/7tv add x")[0] and not s.calls
s = SevenTV(); start(s, token='\ufeffBearer "tok.en"\r\n')("/7tv remove catJAM"); assert s.calls[0][2] == "Bearer tok.en"

# wrong place, bad usage, and a tab closed while waiting: nothing is sent or shown
s = SevenTV()
assert "Twitch channel's tab" in start(s, channel_type=3)("/7tv add x")[0] and "Twitch" in start(s, twitch_id="")("/7tv add x")[0]
for bad in ("", " add", " remove", " remove a b", " rename a", " search", " add a b c", " nonsense a"):
    assert len(start(s)("/7tv" + bad)) == 4, bad
assert not s.calls
assert start(SevenTV(), stays_open=False)("/7tv search x") == []
print("all passed")
