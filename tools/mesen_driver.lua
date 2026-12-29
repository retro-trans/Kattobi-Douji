-- Headless driver for Mesen 2 --testRunner. Reads the job written by tools/play.py.
-- Job lines:  load F | save F | wait N | press BTN[+BTN] HOLD GAP | shot F | dump TYPE START LEN F
--             disk SIDE(0/1/eject) | poke ADDR VAL | watchexec ADDR | log TEXT
local jobfile = JOBFILE
local jobs, i, waitn, held, gap = {}, 1, 0, nil, 0
for l in io.lines(jobfile) do local t = {} for w in l:gmatch("%S+") do t[#t+1] = w end if #t > 0 then jobs[#jobs+1] = t end end
local logf = io.open(jobfile .. ".log", "w")
local function log(s) logf:write(s .. "\n") logf:flush() end
local pend, busy = nil, false
local T = { ram = emu.memType.nesDebug, chr = emu.memType.nesPpuDebug, oam = emu.memType.nesSpriteRam, pal = emu.memType.nesPaletteRam }
local function path(p) return (p:gsub("|", " ")) end
local function writef(p, d) local f = assert(io.open(path(p), "wb")) f:write(d) f:close() end
local shotq = {}
local held2, match = nil, nil
local function rd(a) return emu.read(a, T.ram) end
-- Plays a match with plain A presses and only reads memory: logs and photographs each score / half-inning change.
-- Batting card at $0104+4k: active, marks (2 bits per zone: 0 miss, 1 = first digit, 2 = second digit, 3 bunt), digits.
-- Pitch card at $0124+4k: active, zone (0 = outside: a strike if the batter swings), number. $88 = POW added so far.
local function matchbutton(m)
  local batting = rd(0x7E) == 0
  local base, cur = batting and 0x104 or 0x124, rd(batting and 0x76 or 0x77)
  local want, bs, num = cur, -1, 0
  for k = 0, 7 do
    local c = base + k * 4
    if rd(c) == 1 then
      local sc = 0
      if batting then
        local v = rd(c + 1)
        for q = 0, 3 do local z = (v >> (q * 2)) & 3 if z == 1 or z == 2 then sc = sc + 2 + (rd(c + 1 + z) % 10) * 0.6 end end
      else sc = rd(c + 1) == 0 and 20 or rd(c + 2) % 10 end
      if sc > bs then bs = sc want = k num = sc end
    end
  end
  if cur ~= want and (m.tries or 0) < 14 then m.tries = (m.tries or 0) + 1 return "right" end
  local add = batting and 3 or (num < 4 and 2 or (num < 7 and 1 or 0))
  if rd(0x88) < add and (m.ups or 0) < 3 then m.ups = (m.ups or 0) + 1 return "down" end
  m.tries = 0 m.ups = 0 return "a"
end
local function matchstep()
  local m = match m.left = m.left - 1 m.t = m.t + 1
  if m.t % 8 == 1 then held = { [matchbutton(m)] = true } elseif m.t % 8 == 4 then held = nil end
  local inn, half, l, r = rd(0x7F), rd(0x7E), rd(0x7C), rd(0x7D)
  local key = string.format("inning %d %s  %d-%d", inn + 1, half == 0 and "top" or "bottom", l, r)
  if inn > m.max7f and inn < 20 then m.max7f = inn end
  if m.due and m.t >= m.due then m.due = nil m.n = m.n + 1 writef(string.format("%s_%02d.png", m.prefix, m.n), emu.takeScreenshot()) end
  if key ~= m.last then
    if m.max7f > 0 and inn == 0 then log("match over after " .. m.last) match = nil held = nil return end
    log(key .. "  frame " .. m.t) m.last = key m.due = m.t + 25
  end
  if m.left <= 0 then log("match time limit at " .. key) match = nil held = nil end
end
local function step()
  while waitn == 0 and jobs[i] do
    local j = jobs[i] i = i + 1
    local c = j[1]
    if c == "load" or c == "save" then pend = j return
    elseif c == "wait" then waitn = tonumber(j[2])
    elseif c == "press" then
      held = {} for b in j[2]:gmatch("[^+]+") do held[b] = true end
      waitn = tonumber(j[3] or 4) gap = tonumber(j[4] or 8)
    elseif c == "reset" then emu.reset()
    elseif c == "press2" then
      held2 = {} for b in j[2]:gmatch("[^+]+") do held2[b] = true end
      waitn = tonumber(j[3] or 4) gap = tonumber(j[4] or 8)
    elseif c == "match" then match = { left = tonumber(j[2]), prefix = j[3], n = 0, t = 0, last = "", max7f = emu.read(0x7F, T.ram) } return
    elseif c == "shot" then writef(j[2], emu.takeScreenshot())
    elseif c == "poke" then emu.write(tonumber(j[2], 16), tonumber(j[3], 16), T.ram)
    elseif c == "dump" then
      local t, a, n, o = T[j[2]], tonumber(j[3], 16), tonumber(j[4], 16), {}
      for k = 0, n - 1 do o[k+1] = string.char(emu.read(a + k, t)) end
      writef(j[5], table.concat(o))
    elseif c == "state" then
      local f = {} for k, v in pairs(emu.getState()) do f[#f+1] = k .. "=" .. tostring(v) end table.sort(f) writef(j[2], table.concat(f, "\n"))
    elseif c == "watch" then
      local a, b, kind = tonumber(j[2], 16), tonumber(j[3], 16), emu.callbackType[j[4]]
      emu.addMemoryCallback(function(ad, v) local s = emu.getState()
        log(string.format("%s %04X=%02X pc=%04X a=%02X x=%02X y=%02X f=%d", j[4], ad, v or 0, s["cpu.pc"], s["cpu.a"], s["cpu.x"], s["cpu.y"], s["frameCount"])) end, kind, a, b)
    end
  end
  if not jobs[i] and waitn == 0 and not pend then log("done frame " .. emu.getState()["frameCount"]) logf:close() emu.stop(0) end
end
emu.addEventCallback(function()
  local b = { a=false,b=false,select=false,start=false,up=false,down=false,left=false,right=false }
  if held then for k in pairs(held) do b[k] = true end end
  emu.setInput(b, 0)
  if held2 then
    local c = { a=false,b=false,select=false,start=false,up=false,down=false,left=false,right=false }
    for k in pairs(held2) do c[k] = true end
    emu.setInput(c, 0, 1)  -- Mesen 2.1.1 reads the port from the third argument
  end
end, emu.eventType.inputPolled)
-- Savestates are only legal inside an exec callback. A callback on every instruction is very slow,
-- so it is registered only while a load/save is pending and removed as soon as it has run.
local armed = nil
local function dopend()
  if not pend then return end
  local j = pend pend = nil
  if j[1] == "save" then writef(j[2], emu.createSavestate())
  else local f = assert(io.open(path(j[2]), "rb")) local d = f:read("a") f:close() log("load " .. tostring(emu.loadSavestate(d))) end
end
emu.addEventCallback(function()
  if pend then
    if not armed then armed = emu.addMemoryCallback(dopend, emu.callbackType.exec, 0x0000, 0xFFFF) end
    return
  end
  if armed then emu.removeMemoryCallback(armed, emu.callbackType.exec, 0x0000, 0xFFFF) armed = nil end
  if match then matchstep() return end
  if waitn > 0 then waitn = waitn - 1
    if waitn == 0 and (held or held2) then held = nil held2 = nil waitn = gap end
    if waitn > 0 then return end
  end
  step()
end, emu.eventType.endFrame)
