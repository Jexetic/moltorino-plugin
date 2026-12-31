// Streamer.bot action for the event feed page: forwards the Upcoming Ad trigger's
// details over the WebSocket server, because Streamer.bot's own UpcomingAd event has no data.
using System;

public class CPHInline
{
    public bool Execute()
    {
        CPH.TryGetArg("adLength", out int adLength);
        CPH.TryGetArg("minutes", out int minutes);
        CPH.TryGetArg("nextAdAt", out DateTime nextAdAt);
        CPH.TryGetArg("snoozesLeft", out int snoozesLeft);

        // nextAdAt is UTC per the trigger docs; mark it so the page reads it correctly.
        DateTime utc = nextAdAt.Kind == DateTimeKind.Local ? nextAdAt.ToUniversalTime() : DateTime.SpecifyKind(nextAdAt, DateTimeKind.Utc);

        string json = "{\"sbfeed\":\"UpcomingAd\""
            + ",\"adLength\":" + adLength
            + ",\"minutes\":" + minutes
            + ",\"snoozesLeft\":" + snoozesLeft
            + ",\"nextAdAt\":\"" + utc.ToString("o") + "\"}";
        CPH.WebsocketBroadcastJson(json);
        return true;
    }
}
