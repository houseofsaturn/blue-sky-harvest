#!/usr/bin/env python3
"""
Test the glean half of gleanings.koplugin without a Kindle.

Runs main.lua in LuaJIT (like KOReader) with small stand-ins for the KOReader
modules it uses, then presses the glean buttons, goes offline and online, and
checks what would be sent to Dropbox.

    pip install lupa        (once)
    python3 koreader/tests/test_glean.py
"""
import json
import os
import sys

from lupa import luajit21

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "..", "gleanings.koplugin", "main.lua")

STUBS = r'''
local log = { notes = {}, info = {}, uploads = {}, saved = {}, scheduled = {} }
local store = {}            -- LuaSettings files, by path
local online = false
local responses = {}        -- queue of {code, body} for the next HTTP calls (default 200 "{}")

local function encode(v)
    local t = type(v)
    if t == "nil" then return "null"
    elseif t == "boolean" or t == "number" then return tostring(v)
    elseif t == "string" then
        return '"' .. v:gsub('[%c"\\]', function(c)
            return string.format("\\u%04x", c:byte()) end) .. '"'
    elseif #v > 0 or next(v) == nil then
        local out = {}
        for _, x in ipairs(v) do out[#out + 1] = encode(x) end
        return "[" .. table.concat(out, ",") .. "]"
    else
        local keys = {}
        for k in pairs(v) do keys[#keys + 1] = k end
        table.sort(keys)
        local out = {}
        for _, k in ipairs(keys) do out[#out + 1] = encode(k) .. ":" .. encode(v[k]) end
        return "{" .. table.concat(out, ",") .. "}"
    end
end

local mods = {}
mods["gettext"] = setmetatable({ pgettext = function(_, s) return s end },
    { __call = function(_, s) return s end })
mods["datastorage"] = { getSettingsDir = function() return "/settings" end,
                        getDataDir = function() return "/data" end }
mods["dispatcher"] = { registerAction = function() end }
mods["ui/widget/infomessage"] = { new = function(_, o) o.kind = "info"; return o end }
mods["ui/widget/notification"] = { new = function(_, o) o.kind = "note"; return o end }
mods["json"] = { encode = encode, decode = function(s)
    if s:find("access_token") then return { access_token = "TOKEN" } end
    return { entries = {}, has_more = false } end }
mods["luasettings"] = { open = function(_, path)
    store[path] = store[path] or {}
    local data = store[path]
    return {
        readSetting = function(_, k) return data[k] end,
        saveSetting = function(_, k, v) data[k] = v end,
        flush = function() end,
    } end }
mods["ui/network/manager"] = {
    isOnline = function() return online end,
    isWifiOn = function() return online end,
    runWhenOnline = function(_, f) f() end,
}
mods["ui/uimanager"] = {
    show = function(_, w)
        if w.kind == "note" then table.insert(log.notes, w.text) else table.insert(log.info, w.text) end
    end,
    scheduleIn = function(_, secs, f, arg) table.insert(log.scheduled, function() f(arg) end) end,
    unschedule = function() end,
    setDirty = function() end,
}
mods["ui/widget/container/widgetcontainer"] = { extend = function(_, o)
    o.__index = o
    return o end }
mods["socket.http"] = { request = function(args)
    local body = {}
    if args.source then
        while true do local chunk = args.source(); if not chunk then break end; body[#body + 1] = chunk end
    end
    local r
    if args.url:find("oauth2") then r = { 200, '{"access_token": "TOKEN"}' }
    else r = table.remove(responses, 1) or { 200, "{}" } end
    table.insert(log.uploads, { url = args.url, headers = args.headers, body = table.concat(body), code = r[1] })
    if args.sink then args.sink(r[2]) end
    return 1, r[1], {}, "status"
end }
mods["libs/libkoreader-lfs"] = { attributes = function(path, what)
    if what == "mode" then return "directory" end end, mkdir = function() end, dir = function() return function() end end }
mods["logger"] = { warn = function() end, info = function() end, err = function(...) print("ERR", ...) end, dbg = function() end }
mods["ltn12"] = {
    source = { string = function(s) local done = false
        return function() if done then return nil end done = true return s end end },
    sink = { table = function(t) return function(chunk) if chunk then t[#t + 1] = chunk end return 1 end end,
             file = function() return function() return 1 end end },
}
mods["socket"] = { skip = function(n, ...) return select(n + 1, ...) end }
mods["socketutil"] = { set_timeout = function() end, reset_timeout = function() end,
                       FILE_BLOCK_TIMEOUT = 1, FILE_TOTAL_TIMEOUT = 1 }
mods["util"] = { cleanupSelectedText = function(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end }
mods["apps/filemanager/filemanager"] = {}

require = function(name)
    local m = mods[name]
    if m == nil then error("test: no stand-in for " .. name) end
    return m
end

G_reader_settings = {
    data = {},
    readSetting = function(self, k) return self.data[k] end,
    saveSetting = function(self, k, v) self.data[k] = v end,
    nilOrTrue = function(self, k) return self.data[k] == nil or self.data[k] == true end,
    makeFalse = function(self, k) self.data[k] = false end,
}

-- the Dropbox server KOReader's Cloud storage knows
store["/settings/cloudstorage.lua"] = { cs_servers = {
    { type = "dropbox", name = "cyby", address = "KEY:SECRET", password = "REFRESH",
      sync_source_folder = "/", sync_dest_folder = "/mnt/us/documents/gleanings" } } }

return {
    log = log, store = store,
    set_online = function(v) online = v end,
    respond = function(code, body) table.insert(responses, { code, body or "{}" }) end,
    run_scheduled = function()
        local jobs = log.scheduled; log.scheduled = {}
        for _, f in ipairs(jobs) do f() end
    end,
    queue = function() return (store["/settings/glean-index-queue.lua"] or {}).queue or {} end,
}
'''

failures = 0


def check(name, ok, detail=""):
    global failures
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else "  " + str(detail)))
    if not ok:
        failures += 1


def lua_list(t):
    return [t[i] for i in range(1, len(t) + 1)] if t else []


def main():
    lua = luajit21.LuaRuntime(unpack_returned_tuples=True)
    T = lua.execute(STUBS)
    G = lua.execute(open(MAIN, encoding="utf-8").read())

    # A reader with a book open: a gleaned article, its highlight module, its dictionary.
    hl, dic = {}, {}
    make = lua.eval(r'''function(G, hl, dic)
        local ui = {
            doc_props = { display_title = "The Garden of Forking Paths", authors = "Jorge Luis Borges" },
            document = { file = "/mnt/us/documents/gleanings/garden-of-forking-paths.epub" },
            toc = { getTocTitleByPage = function(_, pos) return "Chapter " .. tostring(pos) end,
                    getTocTitleOfCurrentPage = function() return "Chapter now" end },
            rolling = true,
            menu = { registerToMainMenu = function() end },
            highlight = { buttons = {}, addToHighlightDialog = function(self, id, fn) self.buttons[id] = fn end },
            dictionary = { specs = {}, addToDictButtons = function(self, spec) self.specs[spec.id] = spec end },
        }
        local plugin = setmetatable({ ui = ui }, G)
        plugin:init()
        return plugin, ui
    end''')
    plugin, ui = make(G, hl, dic)

    print("buttons")
    check("glean is in the highlight menu, just after Dictionary", ui.highlight.buttons["06b_glean"] is not None)
    check("glean is in the dictionary window", ui.dictionary.specs["glean"] is not None)

    print("offline glean of a passage")
    T.set_online(False)
    press = lua.eval(r'''function(ui, text)
        local saved = {}
        local this = { selected_text = { text = text, pos0 = "/body/p[3]" }, hold_pos = {},
                       saveHighlight = function(self) saved.drawer = self.selected_text.drawer end,
                       onClose = function() saved.closed = true end }
        local button = ui.highlight.buttons["06b_glean"](this)
        button.callback()
        return saved, button.text
    end''')
    saved, label = press(ui, "  the Library of Babel  ")
    q = lua_list(T.queue())
    check("button reads 'glean' (lower case)", label == "glean", label)
    check("one glean waiting", len(q) == 1, len(q))
    check("passage text cleaned", q and q[0].text == "the Library of Babel", q and q[0].text)
    check("kind is passage", q and q[0].kind == "passage")
    check("title and author kept", q and q[0].title == "The Garden of Forking Paths" and q[0].authors == "Jorge Luis Borges")
    check("file and folder kept (for gleaner's link back)",
          q and q[0].file == "garden-of-forking-paths.epub" and q[0].folder == "gleanings")
    check("chapter kept", q and q[0].chapter == "Chapter /body/p[3]", q and q[0].chapter)
    check("passage stays underlined in the book", saved.drawer == "underscore", saved.drawer)
    check("menu closed", saved.closed is True)
    notes = lua_list(T.log.notes)
    check("says it'll send at the next sync", notes and notes[-1] == "gleaned · sends at the next sync", notes)
    check("nothing sent while offline", len(lua_list(T.log.uploads)) == 0)

    print("offline glean of a word from the dictionary window")
    tap = lua.eval(r'''function(ui, word)
        local b = { width = 10, texts = {} }
        function b:setText(t) table.insert(self.texts, t) end
        function b:disable() self.disabled = true end
        local hb = { width = 10 }
        function hb:setText(t) self.text = t end
        function hb:refresh() end
        local popup = { lookupword = word,
                        highlight = { selected_text = { text = word } },
                        isDocless = function() return false end,
                        button_table = { button_by_id = { glean = b },
                                         getButtonById = function(_, id) return id == "highlight" and hb or nil end } }
        local spec = ui.dictionary.specs["glean"]
        -- like KOReader's DictQuickLookup + Button: enable_func gets the popup, but a
        -- text_func would be called with NO arguments (that crashed the real popup)
        local before = spec.text_func and spec.text_func() or spec.text
        local enabled_before = spec.enable_func(popup)
        spec.callback(popup)
        spec.callback(popup)                -- a second tap does nothing
        return before, b.texts[#b.texts], spec.enable_func(popup), b.disabled, enabled_before,
               popup.save_highlight, popup.highlight.selected_text.drawer, hb.text
    end''')
    before, after, enabled, disabled, enabled_before, save_hl, drawer, hb_text = tap(ui, "fuligin")
    check("word will be saved as a highlight when the window closes", save_hl is True)
    check("word is underlined, like passages", drawer == "underscore", drawer)
    check("window's Highlight button agrees (shows Unhighlight)", hb_text == "Unhighlight", hb_text)
    check("label works the way KOReader asks for it (no arguments)", before == "glean", before)
    check("enabled before the tap", enabled_before is True)
    q = lua_list(T.queue())
    check("two gleans waiting (a second tap is ignored)", len(q) == 2, len(q))
    check("word glean", q and q[-1].kind == "word" and q[-1].text == "fuligin", q and q[-1].text)
    check("word glean uses the current chapter", q and q[-1].chapter == "Chapter now")
    check("button turns into 'gleaned' and greys out", before == "glean" and after == "gleaned" and not enabled and disabled)
    notes = lua_list(T.log.notes)
    check("says how many are waiting", notes[-1] == "gleaned · 2 waiting for the next sync", notes[-1])

    print("Dropbox refuses (no write permission): nothing lost")
    send = lua.eval('''function(plugin, store)
        local server = store["/settings/cloudstorage.lua"].cs_servers[1]
        return plugin:sendGleans("TOKEN", server)
    end''')
    T.respond(400, '{"error_summary": "missing_scope/.."}')
    sent, left, why = send(plugin, T.store)
    check("none sent, both still waiting", sent == 0 and left == 2, (sent, left))
    check("explains the missing permission", why and "files.content.write" in why, why)
    check("stops after the first refusal", len(lua_list(T.log.uploads)) == 1)

    print("sync with Wi-Fi: gleans go up to glean-index/")
    T.log.uploads = lua.table()
    sync = lua.eval('function(plugin) plugin:sync(false) end')
    sync(plugin)
    ups = lua_list(T.log.uploads)
    gl = [u for u in ups if u.url.endswith("/files/upload")]
    check("two uploads", len(gl) == 2, [u.url for u in ups])
    if gl:
        arg = json.loads(gl[0].headers["Dropbox-API-Arg"])
        check("into /glean-index/<id>.json", arg["path"].startswith("/glean-index/") and arg["path"].endswith(".json"), arg)
        check("added, never overwriting", arg["mode"] == "add" and arg["autorename"] is True)
        check("header is plain ASCII", all(ord(c) < 128 for c in gl[0].headers["Dropbox-API-Arg"]))
        body = json.loads(gl[0].body)
        check("upload carries the passage and its source",
              body["text"] == "the Library of Babel" and body["title"] == "The Garden of Forking Paths"
              and body["gleaned_at"] and body["device"] == "cyby" and body["v"] == 1, body)
        body2 = json.loads(gl[1].body)
        check("second upload is the word", body2["text"] == "fuligin" and body2["kind"] == "word")
    check("queue empty afterwards", len(lua_list(T.queue())) == 0)
    info = lua_list(T.log.info)
    check("sync message mentions the gleans", info and "2 gleans sent to the glean-index." in info[-1], info[-1:])
    check("no confusing 'Gleanings: 0 new.'", info and "0 new" not in info[-1], info[-1:])

    print("online glean: sent straight away")
    T.set_online(True)
    T.log.uploads = lua.table()
    press(ui, "Tlön, Uqbar, Orbis Tertius")
    check("says 'gleaned'", lua_list(T.log.notes)[-1] == "gleaned")
    T.run_scheduled()
    ups = [u for u in lua_list(T.log.uploads) if u.url.endswith("/files/upload")]
    check("sent a moment later, without a full sync", len(ups) == 1 and len(lua_list(T.queue())) == 0)
    check("accents survive", ups and json.loads(ups[0].body)["text"] == "Tlön, Uqbar, Orbis Tertius")

    print("long passages are trimmed without breaking a letter")
    T.set_online(False)
    press(ui, "é" * 1000)                   # 2,000 bytes
    item = lua_list(T.queue())[-1]
    text = item.text                        # lupa hands back str only if the bytes are valid UTF-8
    check("still valid UTF-8", isinstance(text, str), type(text))
    if isinstance(text, str):
        check("trimmed to the limit and ends with …",
              text.endswith("…") and len(text.encode()) <= 1503 and set(text[:-1]) == {"é"}, len(text.encode()))

    print()
    print("all passed" if failures == 0 else f"{failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
