-- /7tv add, remove, rename and search: manages the 7TV emotes of the Twitch channel you type it in.
-- Changes need your 7TV token in data/token.txt. It is read from that file so that it never has to
-- be typed into a chat box, and it is only ever sent to 7TV.
local json = require("chatterino.json")

local API = "https://api.7tv.app/v4/gql"
local USAGE = {
    "/7tv add <name, link or ID> [new name] · a name adds the most used match",
    "/7tv remove <name>",
    "/7tv rename <old name> <new name>",
    "/7tv search <name>",
}

-- "channel" and "emote" lookups that the queries below share
local ACTIVE_SET = "users { userByConnection(platform: TWITCH, platformId: $channel) { style { activeEmoteSet { id } } } }"
local EMOTE = "id defaultName channels(page: 1, perPage: 1) { totalCount } owner { mainConnection { platformDisplayName } }"
local SEARCH = "search(query: $emote, sort: { sortBy: TOP_ALL_TIME, order: DESCENDING }, page: 1, perPage: 5) { items { " .. EMOTE .. " } }"

local function say(channel, text)
    if channel:is_valid() then channel:add_system_message("7TV: " .. text) end
end

-- dig(t, "a", "b") is t.a.b, or nil if any step is missing. JSON null is a truthy value here, so
-- plain indexing would mistake it for a result.
local function dig(value, ...)
    for _, key in ipairs({ ... }) do
        if type(value) ~= "table" then return nil end
        value = value[key]
    end
    if value ~= json.null then return value end
end

local function read_token()
    local file = io.open("token.txt", "r")
    if not file then return nil end
    local text = file:read("a")
    file:close()
    -- Notepad can add a byte order mark; the token itself has no spaces or quotes
    local token = text:gsub("^\xEF\xBB\xBF", ""):gsub("[%s\"']", ""):gsub("^[Bb]earer", "")
    return token ~= "" and token or nil
end

local function request(channel, query, variables, token, on_data)
    local req = c2.HTTPRequest.create(c2.HTTPMethod.Post, API)
    req:set_timeout(10000)
    req:set_header("Content-Type", "application/json")
    if token then req:set_header("Authorization", "Bearer " .. token) end
    req:set_payload(json.stringify({ query = query, variables = variables }))
    req:on_success(function(res)
        local ok, body = pcall(json.parse, res:data())
        local err = ok and dig(body, "errors", 1, "message")
        if err then
            say(channel, "that didn't work: " .. err)
        elseif not dig(ok and body, "data") then
            say(channel, "got an answer from 7TV that this plugin doesn't understand")
        else
            on_data(body.data)
        end
    end)
    req:on_error(function(res)
        if res:status() == 401 then
            say(channel, "7TV didn't accept your token, it may have expired. Put a new one in token.txt")
        else
            say(channel, "couldn't reach 7TV (" .. res:error() .. ")")
        end
    end)
    req:execute()
end

-- A 7TV emote ID, from a link or on its own (new style: 26 characters, old style: 24 hex digits).
local function emote_id(text)
    local id = text:match("7tv%.app/emotes/(%w+)") or text
    if (#id == 26 and id:match("^[0-7][0-9A-HJKMNP-TV-Z]+$")) or (#id == 24 and id:match("^%x+$")) then
        return id
    end
end

local function describe(emote)
    return emote.defaultName .. " by " .. (dig(emote, "owner", "mainConnection", "platformDisplayName") or "unknown")
        .. " · used in " .. string.format("%d", dig(emote, "channels", "totalCount") or 0) .. " channels"
end

local function active_set(channel, data)
    local id = dig(data, "users", "userByConnection", "style", "activeEmoteSet", "id")
    if not id then say(channel, channel:get_name() .. " has no active 7TV emote set") end
    return id
end

local function add(channel, token, wanted, new_name)
    local id = emote_id(wanted)
    local query = "query($channel: String!, $emote: " .. (id and "Id!" or "String!") .. ") { " .. ACTIVE_SET
        .. " emotes { " .. (id and "emote(id: $emote) { " .. EMOTE .. " }" or SEARCH) .. " } }"
    request(channel, query, { channel = channel:get_twitch_id(), emote = id or wanted }, token, function(data)
        local emote
        if id then emote = dig(data, "emotes", "emote") else emote = dig(data, "emotes", "search", "items", 1) end
        if not emote then return say(channel, "no emote found for " .. wanted) end
        local set = active_set(channel, data)
        if not set then return end
        request(channel, "mutation($set: Id!, $emote: EmoteSetEmoteId!) { emoteSets { emoteSet(id: $set) { addEmote(id: $emote) { id } } } }",
            { set = set, emote = { emoteId = emote.id, alias = new_name } }, token, function()
                say(channel, "added " .. describe(emote) .. (new_name and " · as " .. new_name or ""))
            end)
    end)
end

-- Finds the emote called `name` in the channel's set and calls on_found(set id, { emoteId, alias }).
local function find_in_set(channel, token, name, on_found)
    request(channel, "query($channel: String!) { " .. ACTIVE_SET .. " }", { channel = channel:get_twitch_id() }, token, function(data)
        local set = active_set(channel, data)
        if not set then return end
        local function page(n)
            request(channel, "query($set: Id!, $page: Int!) { emoteSets { emoteSet(id: $set) { emotes(page: $page, perPage: 1000) { pageCount items { id alias } } } } }",
                { set = set, page = n }, token, function(result)
                    local emotes = dig(result, "emoteSets", "emoteSet", "emotes")
                    for _, e in ipairs(dig(emotes, "items") or {}) do
                        if e.alias == name then return on_found(set, { emoteId = e.id, alias = e.alias }) end
                    end
                    if n < (dig(emotes, "pageCount") or 0) then return page(n + 1) end
                    say(channel, channel:get_name() .. " has no 7TV emote called " .. name .. " (capital letters matter)")
                end)
        end
        page(1)
    end)
end

local function remove(channel, token, name)
    find_in_set(channel, token, name, function(set, emote)
        request(channel, "mutation($set: Id!, $emote: EmoteSetEmoteId!) { emoteSets { emoteSet(id: $set) { removeEmote(id: $emote) { id } } } }",
            { set = set, emote = emote }, token, function()
                say(channel, "removed " .. name .. " · undo with /7tv add " .. emote.emoteId .. " " .. name)
            end)
    end)
end

local function rename(channel, token, name, new_name)
    find_in_set(channel, token, name, function(set, emote)
        request(channel, "mutation($set: Id!, $emote: EmoteSetEmoteId!, $name: String!) { emoteSets { emoteSet(id: $set) { updateEmoteAlias(id: $emote, alias: $name) { id } } } }",
            { set = set, emote = emote, name = new_name }, token, function()
                say(channel, "renamed " .. name .. " to " .. new_name)
            end)
    end)
end

local function search(channel, wanted)
    request(channel, "query($emote: String!) { emotes { " .. SEARCH .. " } }", { emote = wanted }, nil, function(data)
        local items = dig(data, "emotes", "search", "items") or {}
        if not items[1] then return say(channel, "no emote found for " .. wanted) end
        for _, emote in ipairs(items) do
            say(channel, describe(emote) .. " · https://7tv.app/emotes/" .. emote.id)
        end
    end)
end

c2.register_command("/7tv", function(ctx)
    local channel = ctx.channel
    local _, action, first, second, extra = table.unpack(ctx.words)
    if extra then first = nil end -- emote names have no spaces, so this is a typo: show the usage

    if action == "search" and first and not second then return search(channel, first) end
    local edits = (action == "add" and first) or (action == "remove" and first and not second) or (action == "rename" and second)
    if not edits or not first then
        for _, line in ipairs(USAGE) do say(channel, line) end
        return
    end

    if channel:get_type() ~= c2.ChannelType.Twitch or channel:get_twitch_id() == "" then
        return say(channel, "use this in a Twitch channel's tab, once it has loaded")
    end
    local token = read_token()
    if not token then
        return say(channel, "no token yet. Save your 7TV token as token.txt in this plugin's data folder")
    end
    if action == "add" then
        add(channel, token, first, second)
    elseif action == "remove" then
        remove(channel, token, first)
    else
        rename(channel, token, first, second)
    end
end)
