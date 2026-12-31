# Streamer.bot setup for the Moltorino plugin

Ads need three small Streamer.bot actions, because Streamer.bot's own ad events arrive without details.
Hype trains and follows need nothing here. If you already did this for the event feed page, you're done:
they are the same actions.

## 1. WebSocket server

In Streamer.bot: **Servers/Clients → WebSocket Server**.

- Address `127.0.0.1`, port `8080`, endpoint `/` (the defaults).
- Tick **Auto Start**, then click **Start Server**.
- Leave authentication off. The plugin doesn't support a password.

## 2. Accounts

Under **Platforms**, connect Twitch as the **broadcaster** account, and Kick if you want Kick follows.

## 3. Import the three ad actions

Click **Import**, paste the string below into **Import String**, then click **Import**.
It creates three actions in an "Event feed" group:

| Action | Trigger | What it does |
| --- | --- | --- |
| Feed: upcoming ad | Twitch → Ads → Upcoming Ad (5, 4, 3, 2, 1 min) | Sends the ad time, length and snoozes left |
| Feed: ad started | Twitch → Ads → Ad Run | Sends the ad break length |
| Feed: ad schedule | none (the plugin runs it every 10 s while an ad countdown is showing) | Sends your snooze count so snoozes are noticed |

```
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
```

## 4. After importing

1. **Feed: ad schedule**: right-click in its sub-actions, add **Twitch → Ads → Get Ad Schedule**, and drag it **above** the C# step.
2. Open the C# step in each of the three actions and click **Compile**. It should say it compiled successfully. Then **Save and Compile**.
3. Check the triggers: "Feed: upcoming ad" should show **Upcoming Ad**, and "Feed: ad started" should show **Ad Run**. If either shows something else, delete it and add the right trigger from **Twitch → Ads**.
4. Keep the name **Feed: ad schedule** exactly. The plugin runs that action by name.

## Files

- `streamerbot-all-actions.import.txt`: the import string above.
- `streamerbot-upcoming-ad.cs`, `streamerbot-ad-run.cs`, `streamerbot-ad-schedule.cs`: the C# code inside it.
- `make_bundle.py`: rebuilds the import string after a C# change: `python3 make_bundle.py . > streamerbot-all-actions.import.txt`
