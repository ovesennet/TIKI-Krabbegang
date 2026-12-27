-- KRABBEGANG - mame-drive.lua: runs the TIKI-100 in MAME by a list of steps.
--
-- Loaded with MAME's -autoboot_script. It replays a list of steps against the
-- emulated machine using MAME's own facilities, so no input goes through
-- Windows: MAME ignores injected keystrokes.
--
-- Steps arrive in the TIKI_MAME_STEPS environment variable, separated by
-- semicolons, and run in order:
--
--   wait:<frames>   let the machine run for N frames (tiki100 is ~50 Hz)
--   until:A:V:N     run until the byte at hex address A is hex V, at most N
--                   frames (logs how long it took, or that it timed out)
--   post:<text>     type text via the natural keyboard; "\n" is RETURN,
--                   "\e" is ESC (BRYT)
--   hold:P|p  P|40  hold an ioport field down for N frames, then release it;
--                   the field can also be given by its mask, as in Y12|#02|8
--                   (for keys whose names are not ASCII, such as the arrows)
--   ports           list every ioport tag/field, to find hold targets
--   keys            list every ioport field with its bit mask, one per line
--   bind:<tag>|<f>  report the host key bound to a matrix key
--   clk:<tag>       report a device's clock in Hz
--   snap            write a PNG into the snapshot directory
--   peek:A:N        log N bytes of memory from hex address A
--   poke:A:<hex>    write bytes to memory from hex address A, all in one frame
--   pc, cpu         log the program counter, or all the Z80's registers
--   devs            list every device
--   ay              from now on, log every write to the AY: frame time, register, value
--   reads:A:N       log every read of N bytes from hex address A: time, address
--   quit            exit MAME
--
-- A hold step returns immediately, so a following wait runs while the key is
-- still down. That matters because the game scans the keyboard matrix itself:
-- a natural-keyboard post taps a key for a frame or two only, which the game
-- can miss.
--
-- A post step is not considered finished until the keyboard queue has
-- drained, so a following wait measures from the last character actually
-- typed rather than from the moment the text was queued.

local steps = {}
for item in (os.getenv("TIKI_MAME_STEPS") or ""):gmatch("[^;]+") do
    steps[#steps + 1] = item
end

local index = 1
local trace = {}       -- what the taps saw, written to the log at the end
local countdown = 0
local draining = false
local waiting = nil    -- an until step: { addr, value, frames left, frames taken }
local holds = {}

local function find_field(tag, name)
    local port = manager.machine.ioport.ports[":" .. tag]
    if not port then
        return nil, "no port :" .. tag
    end
    local field = port.fields[name]
    local mask = name:match("^#(%x+)$")
    if not field and mask then
        for _, f in pairs(port.fields) do
            if f.mask == tonumber(mask, 16) then field = f end
        end
    end
    if not field then
        return nil, "no field " .. name .. " on :" .. tag
    end
    return field
end

local function unescape(text)
    return (text:gsub("\\n", "\n"):gsub("\\t", "\t"):gsub("\\e", "\27"))
end

local function log(message)
    print("[tiki] " .. message)
    -- Start-Process does not capture MAME's stdout, so mirror the trace into a
    -- file that the tests can read back.
    local path = os.getenv("TIKI_MAME_LOG")
    if path then
        local f = io.open(path, "a")
        if f then
            f:write(message .. "\n")
            f:close()
        end
    end
end

local function run_step(step)
    local verb, argument = step:match("^(%a+):?(.*)$")

    if verb == "wait" then
        countdown = tonumber(argument) or 0
    elseif verb == "until" then
        local addr, value, frames = argument:match("^(%x+):(%x+):(%d+)$")
        if addr then
            waiting = { tonumber(addr, 16), tonumber(value, 16), tonumber(frames), 0 }
        else
            log("bad until step: " .. step)
        end
    elseif verb == "post" then
        local text = unescape(argument)
        log("post " .. string.format("%q", text))
        manager.machine.natkeyboard:post(text)
        draining = true
    elseif verb == "snap" then
        log("snapshot")
        manager.machine.video:snapshot()
    elseif verb == "hold" then
        -- hold:<tag>|<field>|<frames> -- press a matrix key and keep it down.
        local tag, name, frames = argument:match("^([^|]+)|([^|]+)|(%d+)$")
        if tag then
            local field, err = find_field(tag, name)
            if field then
                field:set_value(1)
                holds[#holds + 1] = { field = field, frames = tonumber(frames) }
                log(string.format("hold %s/%s for %s", tag, name, frames))
            else
                log("hold failed: " .. tostring(err))
            end
        else
            log("bad hold step: " .. step)
        end
    elseif verb == "pc" then
        local ok, result = pcall(function ()
            return string.format("%04X", manager.machine.devices[":z80"].state["PC"].value)
        end)
        log("pc = " .. tostring(result))
    elseif verb == "ports" then
        local ok, result = pcall(function ()
            local out = {}
            for tag, port in pairs(manager.machine.ioport.ports) do
                for name in pairs(port.fields) do
                    out[#out + 1] = tag .. "/" .. name
                end
            end
            table.sort(out)
            return table.concat(out, " | ")
        end)
        log("ports: " .. tostring(result))
    elseif verb == "cpu" then
        -- Log the Z80's registers, including I and the interrupt mode.
        local ok, result = pcall(function ()
            local out = {}
            local st = manager.machine.devices[":z80"].state
            for _, name in ipairs({ "PC", "SP", "AF", "BC", "DE", "HL", "IX", "IY", "I", "R", "IM", "IFF1", "IFF2" }) do
                if st[name] then
                    out[#out + 1] = string.format("%s=%X", name, st[name].value)
                end
            end
            return table.concat(out, " ")
        end)
        log("cpu: " .. tostring(result))
    elseif verb == "keys" then
        -- One line per ioport field with its mask: the keyboard matrix, as in
        -- src/plat/keys.inc.
        local ok, err = pcall(function ()
            local out = {}
            for tag, port in pairs(manager.machine.ioport.ports) do
                for name, field in pairs(port.fields) do
                    local bound = manager.machine.input:seq_name(field:input_seq("standard"))
                    out[#out + 1] = string.format("key %s %02X %s = %s", tag, field.mask, name, bound)
                end
            end
            table.sort(out)
            for _, line in ipairs(out) do log(line) end
        end)
        if not ok then log("keys failed: " .. tostring(err)) end
    elseif verb == "bind" then
        -- bind:<tag>|<field> -- report the host key currently bound to a
        -- matrix key, so controls can be documented without guessing.
        local tag, name = argument:match("^([^|]+)|(.+)$")
        local field, err = find_field(tag, name)
        if not field then
            log("bind: " .. tostring(err))
        else
            local ok, result = pcall(function ()
                local input = manager.machine.input
                return input:seq_name(field:input_seq("standard"))
            end)
            log("bind: " .. tag .. "/" .. name .. " = " .. tostring(result)
                .. " mask=" .. string.format("0x%02X", field.mask))
        end
    elseif verb == "clk" then
        -- clk:<tag> -- report a device's clock, e.g. to derive AY tone periods.
        local ok, result = pcall(function ()
            local dev = manager.machine.devices[argument]
            if not dev then return "no device " .. argument end
            return tostring(dev.clock)
        end)
        log("clk: " .. argument .. " = " .. tostring(result))
    elseif verb == "devs" then
        local ok, result = pcall(function ()
            local out = {}
            for tag in pairs(manager.machine.devices) do
                out[#out + 1] = tag
            end
            table.sort(out)
            return table.concat(out, " ")
        end)
        log("devs: " .. tostring(result))
    elseif verb == "peek" then
        -- peek:<hexaddr>:<count> -- dump Z80 memory, for inspecting game state
        -- without reading digits from a picture.
        local addr, count = argument:match("^(%x+):(%d+)$")
        if addr then
            local base = tonumber(addr, 16)
            local ok, result = pcall(function ()
                local space = manager.machine.devices[":z80"].spaces["program"]
                local out = {}
                for i = 0, tonumber(count) - 1 do
                    out[#out + 1] = string.format("%02X", space:read_u8(base + i))
                end
                return table.concat(out, " ")
            end)
            if ok then
                log(string.format("peek %04X = %s", base, result))
            else
                log("peek failed: " .. tostring(result))
            end
        else
            log("bad peek step: " .. step)
        end
    elseif verb == "poke" then
        -- poke:<hexaddr>:<hexbytes> -- write bytes of Z80 memory (two hex
        -- digits each, all in the same frame), to set up a state for a test.
        local addr, value = argument:match("^(%x+):(%x+)$")
        if addr and #value % 2 == 0 then
            local ok, result = pcall(function ()
                local space = manager.machine.devices[":z80"].spaces["program"]
                local base = tonumber(addr, 16)
                for i = 0, #value / 2 - 1 do
                    space:write_u8(base + i, tonumber(value:sub(2 * i + 1, 2 * i + 2), 16))
                end
            end)
            log(ok and string.format("poke %s = %s", addr, value)
                or ("poke failed: " .. tostring(result)))
        else
            log("bad poke step: " .. step)
        end
    elseif verb == "ay" then
        local io, reg = manager.machine.devices[":z80"].spaces["io"], 0
        tiki_ay = io:install_write_tap(0, io.address_mask, "ay", function (port, value)
            if port & 0xFE ~= 0x16 then return end      -- (OUT puts A in the address, too)
            if port & 1 == 0 then reg = value
            else trace[#trace + 1] = string.format("ay %.4f %d %d", manager.machine.time:as_double(), reg, value) end
        end)
        log("ay on")
    elseif verb == "reads" then
        local addr, count = argument:match("^(%x+):(%d+)$")
        local first = tonumber(addr, 16)
        tiki_reads = manager.machine.devices[":z80"].spaces["program"]:install_read_tap(first, first + tonumber(count) - 1, "reads", function (a)
            trace[#trace + 1] = string.format("read %.4f %04X", manager.machine.time:as_double(), a)
        end)
        log("reads on")
    elseif verb == "quit" then
        if #trace > 0 then log(table.concat(trace, "\n")) end
        log("exit")
        manager.machine:exit()
    else
        log("unknown step: " .. step)
    end
end

-- The notifier subscription must stay referenced: MAME cancels the callback
-- when the returned token is garbage-collected, so this global is load-bearing
-- rather than decorative.
tiki_subscription = emu.add_machine_frame_notifier(function ()
    -- Release expired holds first, so a key held for N frames is down for
    -- exactly the N frames that follow the hold step.
    for i = #holds, 1, -1 do
        local entry = holds[i]
        entry.frames = entry.frames - 1
        if entry.frames <= 0 then
            entry.field:set_value(0)
            table.remove(holds, i)
        end
    end

    if index > #steps then
        return
    end

    -- Hold here until the natural keyboard has typed everything queued by the
    -- previous post step.
    if draining then
        if manager.machine.natkeyboard.is_posting then
            return
        end
        draining = false
    end

    if countdown > 0 then
        countdown = countdown - 1
        return
    end

    if waiting then
        local space = manager.machine.devices[":z80"].spaces["program"]
        if space:read_u8(waiting[1]) == waiting[2] then
            log(string.format("until %04X = %02X after %d frames", waiting[1], waiting[2], waiting[4]))
            waiting = nil
        elseif waiting[3] <= 0 then
            log(string.format("until %04X = %02X timed out", waiting[1], waiting[2]))
            waiting = nil
        else
            waiting[3] = waiting[3] - 1
            waiting[4] = waiting[4] + 1
            return
        end
    end

    local step = steps[index]
    index = index + 1
    run_step(step)
end)

log(#steps .. " steps queued")
