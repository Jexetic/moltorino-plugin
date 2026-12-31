// Streamer.bot action "Feed: ad started" for the event feed page: forwards the Ad Run
// trigger's details, because Streamer.bot's own AdRun WebSocket event has no data.
using System;

public class CPHInline
{
    public bool Execute()
    {
        CPH.TryGetArg("adLength", out int adLength);
        CPH.TryGetArg("adScheduled", out bool adScheduled);
        CPH.WebsocketBroadcastJson("{\"sbfeed\":\"AdRun\",\"adLength\":" + adLength
            + ",\"adScheduled\":" + (adScheduled ? "true" : "false") + "}");
        return true;
    }
}
