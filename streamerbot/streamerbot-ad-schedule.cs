// Streamer.bot action "Feed: ad schedule" for the event feed page. Put it after a
// Twitch > Ads > Get Ad Schedule sub-action. The page runs this action every 30 s
// and notices a snooze when the snooze count drops.
using System;

public class CPHInline
{
    public bool Execute()
    {
        if (!CPH.TryGetArg("snoozeCount", out int snoozeCount))
            return true; // Get Ad Schedule sub-action missing or failed

        string json = "{\"sbfeed\":\"AdSchedule\",\"snoozeCount\":" + snoozeCount;
        // Not in the docs' variable list; sent only if Streamer.bot provides it.
        if (CPH.TryGetArg("nextAdAt", out DateTime nextAdAt) && nextAdAt > DateTime.MinValue)
        {
            DateTime utc = nextAdAt.Kind == DateTimeKind.Local ? nextAdAt.ToUniversalTime() : DateTime.SpecifyKind(nextAdAt, DateTimeKind.Utc);
            json += ",\"nextAdAt\":\"" + utc.ToString("o") + "\"";
        }
        CPH.WebsocketBroadcastJson(json + "}");
        return true;
    }
}
