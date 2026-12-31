# Builds one Streamer.bot import string holding all the feed's actions.
# Format base64("SBAE" + gzip(json)), export version 23, copied from the docs' quotes-commands example.
# Trigger type codes from the official 2024 starter pack: 186 = Upcoming Ad ("Ad Warning"),
# 139 = Ad Run ("Ads Begin", whose code reads %adLength%).
import base64, gzip, json, uuid, sys, os
folder = sys.argv[1]
ACTIONS = [
  ('Feed: upcoming ad', 'streamerbot-upcoming-ad.cs', {"minutes": [5, 4, 3, 2, 1], "type": 186}),
  ('Feed: ad started', 'streamerbot-ad-run.cs', {"type": 139}),
  ('Feed: ad schedule', 'streamerbot-ad-schedule.cs', None),  # no trigger: the page runs it
]
def action(name, file, trig):
    code = open(os.path.join(folder, file), encoding='utf-8').read().replace('\r\n', '\n').replace('\n', '\r\n')
    triggers = [] if trig is None else [{**{k: v for k, v in trig.items() if k != "type"}, "id": str(uuid.uuid4()),
                                          "type": trig["type"], "enabled": True, "exclusions": []}]
    return {"id": str(uuid.uuid4()), "queue": "00000000-0000-0000-0000-000000000000", "enabled": True,
            "excludeFromHistory": False, "excludeFromPending": False, "name": name, "group": "Event feed",
            "alwaysRun": False, "randomAction": False, "concurrent": False, "triggers": triggers,
            "subActions": [{"name": None, "description": None,
                            "references": ["C:\\Windows\\Microsoft.NET\\Framework64\\v4.0.30319\\mscorlib.dll"],
                            "byteCode": base64.b64encode(code.encode('utf-8')).decode(),
                            "precompile": False, "delayStart": False, "saveResultToVariable": False, "saveToVariable": None,
                            "id": str(uuid.uuid4()), "weight": 0.0, "type": 99999, "parentId": None, "enabled": True, "index": 0}],
            "collapsedGroups": []}
export = {"meta": {"name": "Event feed", "author": "Tyler", "version": "1.0.0",
                   "description": "Actions that send Twitch ad info to the local event feed page.",
                   "autoRunAction": None, "minimumVersion": None},
          "data": {"actions": [action(*a) for a in ACTIONS], "queues": [], "commands": [],
                   "websocketServers": [], "websocketClients": [], "timers": []},
          "version": 23, "exportedFrom": "1.0.1", "minimumVersion": "1.0.0-alpha.1"}
data = json.dumps(export, indent=2).replace('\n', '\r\n').encode('utf-8')
print(base64.b64encode(b'SBAE' + gzip.compress(data, mtime=0)).decode())
