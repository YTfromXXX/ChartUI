-- AMAGI PRECISION SYSTEMS — QPU Digital Clock
-- cure-S2-r58 | CLOCK namespace natives integration
-- QPU_NODES=12 mapped to 12-hour clock topology

local QPU_NODES = 12
local QPU_EDGES = {{0,2},{1,4},{2,7},{3,8},{5,10},{6,11}}
local KERNEL_INSTANCES = {0,2,4,6,8,10,1}
local AMAGI_BONUS = 0.820

local clockVisible = false
local clockData = {
  hours   = 0,
  minutes = 0,
  seconds = 0,
  posix   = 0,
  bpm     = 108,
  mente   = 0.0,
}

-- CLOCK namespace: GetClockHours / GetClockMinutes / GetClockSeconds
-- https://docs.fivem.net/natives/?_0x25223CA6B4F1D134 (GET_CLOCK_HOURS)
-- https://docs.fivem.net/natives/?_0x13D2B8ADD946D5A0 (GET_CLOCK_MINUTES)
-- https://docs.fivem.net/natives/?_0x494E97C2EF27C470 (GET_CLOCK_SECONDS)
-- https://docs.fivem.net/natives/?_0x8EE1F21D (GET_POSIX_TIME)

local function readClock()
  local h = GetClockHours()
  local m = GetClockMinutes()
  local s = GetClockSeconds()
  local posix = GetPosixTime()
  -- BPM derives from minutes: 90 + floor(m / 60 * 50) → 90–140 range (Famidance Kit hdna)
  local bpm = 90 + math.floor((m / 60.0) * 50)
  -- MENTE score: (h/12 * phi + m/60) * AMAGI_BONUS, clamped to [0, 2.288]
  local phi = 1.618033
  local mente = math.min(((h / 12.0) * phi + (m / 60.0)) * AMAGI_BONUS, 2.288)

  return {
    hours   = h,
    minutes = m,
    seconds = s,
    posix   = posix,
    bpm     = bpm,
    mente   = mente,
  }
end

-- QPU node → clock position mapping (12 nodes = 12 hour markers)
-- Node index n → angle: (n / QPU_NODES) * 2π
local function nodeToAngle(n)
  return (n / QPU_NODES) * 2 * math.pi - (math.pi / 2)
end

-- Send clock state to NUI
local function pushNUI(data)
  SendNUIMessage({
    type    = 'CLOCK_UPDATE',
    hours   = data.hours,
    minutes = data.minutes,
    seconds = data.seconds,
    posix   = data.posix,
    bpm     = data.bpm,
    mente   = data.mente,
    nodes   = QPU_NODES,
    edges   = QPU_EDGES,
    kernel  = KERNEL_INSTANCES,
    amagi   = AMAGI_BONUS,
  })
end

-- Toggle NUI visibility
local function toggleClock()
  clockVisible = not clockVisible
  SetNuiFocus(clockVisible, clockVisible)
  SendNUIMessage({ type = 'TOGGLE', visible = clockVisible })
  if clockVisible then
    TriggerEvent('amagi:clockOpened')
  end
end

-- Main clock loop
Citizen.CreateThread(function()
  while true do
    if clockVisible then
      clockData = readClock()
      pushNUI(clockData)
    end
    Citizen.Wait(1000)
  end
end)

-- Command: /qpuclock
RegisterCommand('qpuclock', function()
  toggleClock()
end, false)

-- Command: /amagiclock (alias)
RegisterCommand('amagiclock', function()
  toggleClock()
end, false)

-- NUI callback: close button
RegisterNUICallback('close', function(data, cb)
  clockVisible = false
  SetNuiFocus(false, false)
  SendNUIMessage({ type = 'TOGGLE', visible = false })
  cb({})
end)

-- Keybind: F9
RegisterKeyMapping('qpuclock', 'AMAGI QPU Clock', 'keyboard', 'F9')

-- Export: get current clock data for Helix Arena
exports('getClockData', function()
  return clockData
end)

exports('getNodeAngle', function(n)
  return nodeToAngle(n)
end)
