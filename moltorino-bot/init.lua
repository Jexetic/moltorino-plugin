-- Posts Twitch ad and hype train countdowns, and new Twitch and Kick followers, in your own channel as system messages (only you see them).
-- The ad details come from the Streamer.bot actions "Feed: upcoming ad", "Feed: ad started" and
-- "Feed: ad schedule", which broadcast { sbfeed = "UpcomingAd" | "AdRun" | "AdSchedule", ... }
-- over Streamer.bot's WebSocket server. Hype trains and follows are Streamer.bot's own events.
local json = require("chatterino.json")

local URL = "ws://127.0.0.1:8080/"
local WARN_AT = { [5] = true, [1] = true } -- Streamer.bot warns at 5, 4, 3, 2 and 1 min
local FOLLOW_GAP = 10 -- a follow within this many seconds of the last one joins its line
local FOLLOW_NAMES = 5 -- names shown in that line; the oldest make way for new ones

local ws -- keep a reference: the socket closes when it is garbage collected
local status = "connecting to Streamer.bot"

local function count(n, unit)
    return n .. " " .. unit .. (n == 1 and "" or "s")
end

-- Your own channel, or nil while it isn't open in a tab.
local function my_channel()
    return c2.Channel.by_name(c2.current_account():login())
end

local function now()
    return c2.DateTime.current_utc():to_unix_milliseconds()
end

local function mmss(ms)
    local seconds = math.ceil(ms / 1000)
    return string.format("%d:%02d", seconds // 60, seconds % 60)
end

local lines = {} -- the latest "ad", "train" and "follow" chat lines, which can still change

-- Looks like Moltorino's own system messages. (add_system_message can't be used: it doesn't
-- return the message, and only a message we hold can be replaced.)
local function system_message(text, time)
    return c2.Message.new({
        flags = c2.MessageFlag.System | c2.MessageFlag.DoNotTriggerNotification,
        message_text = text,
        search_text = text,
        elements = {
            { type = "timestamp", time = time },
            { type = "text", text = text, color = "system" },
        },
    })
end

local function set_text(l, text)
    local replacement = system_message(text, l.posted)
    if l.channel:is_valid() then
        l.channel:replace_message(l.message, replacement)
        l.message = replacement
    end
end

-- Stops a countdown and leaves `text` in its place.
local function finish(l, text)
    l.done = true
    set_text(l, text)
end

local function post(text)
    local channel = my_channel()
    if not channel then
        c2.log(c2.LogLevel.Warning, "Your own channel is not open, so this was not shown: " .. text)
        return
    end
    local l = { channel = channel, posted = now() }
    l.message = system_message(text, l.posted)
    channel:add_message(l.message)
    return l
end

-- Posts the connection status when it changes. At startup the connection can be ready before your
-- channel's tab is, so this waits for the tab.
local function set_status(new)
    if new == status then return end
    status = new
    local function show()
        if status ~= new then return end
        if my_channel() then
            post("Moltorino.bot: " .. new)
        else
            c2.later(show, 1000)
        end
    end
    show()
end

-- Posts a line that counts down to `ends` in place. text(left) gives its text while it runs,
-- `final` is what it says once it is over or a newer line of the same kind takes over.
local function count_down(kind, ends, text, final)
    if lines[kind] and not lines[kind].done then
        finish(lines[kind], lines[kind].final)
    end
    local l = post(text(mmss(math.max(ends - now(), 0))))
    lines[kind] = l
    if not l then return end
    l.ends, l.text, l.final = ends, text, final

    local function tick()
        if l.done then return end
        local left = l.ends - now()
        if left <= 0 then
            finish(l, l.final)
        else
            set_text(l, l.text(mmss(left)))
            c2.later(tick, 1000)
        end
    end
    c2.later(tick, 1000)
    return l
end

-- Broadcast data, whether it arrives raw or wrapped in a General.Custom event.
local function forwarded(msg)
    local p = msg
    if msg.event and msg.event.source == "General" then
        p = msg.data and msg.data.data or msg.data
    end
    if type(p) == "string" then
        local ok, parsed = pcall(json.parse, p)
        p = ok and parsed
    end
    return type(p) == "table" and p or {}
end

local snoozes -- ad snoozes left as last reported

-- While a warning counts down, asks Streamer.bot for the snooze count every 10 seconds.
local function check_snooze(l)
    if not l.done then
        ws:send_text(json.stringify({ request = "DoAction", id = "ad-schedule", action = { name = "Feed: ad schedule" } }))
        c2.later(function() check_snooze(l) end, 10000)
    end
end

-- One line per level, updated in place as the train progresses. The docs have no schema for these
-- events; the snake_case names are from Streamer.bot's own client library (@streamerbot/client 2.0.2).
local function hype_train(type, d)
    local l = lines.train
    if type == "HypeTrainEnd" then
        if l then finish(l, "Hype train ended" .. (d.level and " at level " .. d.level or "")) end
        lines.train = nil
        return
    end

    local expires = d.expires_at or d.expiresAt
    if not (expires and d.level and d.progress and d.goal) then
        if type == "HypeTrainStart" then post("Hype train started") end
        return
    end
    local ends = c2.DateTime.from_iso_string(expires):to_unix_milliseconds()
    local percent = math.floor(d.progress / d.goal * 100)
    local function text(left)
        return "Hype train level " .. d.level .. " · " .. percent .. "% · " .. left .. " left"
    end

    if l and not l.done and l.level == d.level then
        l.ends, l.text = ends, text
        set_text(l, text(mmss(math.max(ends - now(), 0))))
    else
        l = count_down("train", ends, text, "Hype train reached level " .. d.level)
        if l then l.level = d.level end
    end
end

-- The docs give targetUser (Twitch) and user (Kick); Streamer.bot's client library gives user_name (Twitch).
-- Follows in quick succession share one line, updated in place.
local function follow(platform, d)
    local name = d.user_name or (d.targetUser or d.user or {}).name
    local l = lines.follow
    if not l or now() - l.last > FOLLOW_GAP * 1000 or not l.channel:is_valid() then
        l = post("New " .. platform .. " follower" .. (name and ": " .. name or ""))
        lines.follow = l
        if not l then return end
        l.count, l.latest = 0, {}
    end
    l.last, l.count = now(), l.count + 1
    table.insert(l.latest, { platform = platform, name = name or "someone" })
    if #l.latest > FOLLOW_NAMES then table.remove(l.latest, 1) end
    if l.count == 1 then return end

    local names = { Twitch = {}, Kick = {} }
    for _, f in ipairs(l.latest) do table.insert(names[f.platform], f.name) end
    local text = l.count .. " new followers" .. (l.count > FOLLOW_NAMES and ", latest " .. FOLLOW_NAMES or "")
    for _, p in ipairs({ "Twitch", "Kick" }) do
        if #names[p] > 0 then text = text .. " · " .. p .. ": " .. table.concat(names[p], ", ") end
    end
    set_text(l, text)
end

local function on_text(data)
    local msg = json.parse(data)
    if msg.request == "Hello" then
        if msg.authentication then
            set_status("connected, but Streamer.bot's WebSocket server asks for a password, which this plugin doesn't support")
        else
            set_status("connected to Streamer.bot")
        end
        ws:send_text(json.stringify({ request = "Subscribe", id = "subscribe", events = {
            General = { "Custom" },
            Twitch = { "HypeTrainStart", "HypeTrainUpdate", "HypeTrainLevelUp", "HypeTrainEnd", "Follow" },
            Kick = { "Follow" },
        } }))
        return
    end

    local p = forwarded(msg)
    if p.sbfeed == "UpcomingAd" then
        snoozes = p.snoozesLeft
        if WARN_AT[p.minutes] then
            local details = " · " .. count(p.adLength, "second") .. " long · " .. count(snoozes, "snooze") .. " left"
            local l = count_down("ad", c2.DateTime.from_iso_string(p.nextAdAt):to_unix_milliseconds(),
                function(left) return "Ad break in " .. left .. details end,
                "Ad break in " .. count(p.minutes, "minute") .. details)
            if l then
                l.upcoming = true
                check_snooze(l)
            end
        end
    elseif p.sbfeed == "AdSchedule" then
        -- Twitch sends no snooze event, so a snooze shows as a drop in the snooze count.
        local l = lines.ad
        if l and l.upcoming and not l.done and p.snoozeCount < snoozes then
            finish(l, "Ad break snoozed · " .. count(p.snoozeCount, "snooze") .. " left")
        end
        snoozes = p.snoozeCount
    elseif p.sbfeed == "AdRun" then
        count_down("ad", now() + p.adLength * 1000,
            function(left) return "Ad break running · " .. left .. " left" end,
            "Ad break over")
    elseif msg.event and msg.event.source == "Twitch" and msg.event.type:find("^HypeTrain") then
        hype_train(msg.event.type, msg.data or {})
    elseif msg.event and msg.event.type == "Follow" then
        follow(msg.event.source, msg.data or {})
    end
end

local function connect()
    ws = c2.WebSocket.new(URL, {
        on_text = on_text,
        on_close = function()
            set_status("not connected to Streamer.bot (retrying every 5 seconds)")
            c2.later(connect, 5000)
        end,
    })
end

local function show_status(ctx)
    local where = my_channel() and "Warnings appear in " .. c2.current_account():login() .. "'s chat."
        or "Your own channel is not open in Moltorino, so warnings have nowhere to appear."
    ctx.channel:add_system_message("Moltorino.bot: " .. status .. ". " .. where)
end

for _, name in ipairs({ "/moltorinobot", "/sbot", "/streamerbot" }) do
    c2.register_command(name, show_status)
end

connect()
