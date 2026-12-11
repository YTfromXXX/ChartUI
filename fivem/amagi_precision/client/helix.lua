-- AMAGI PRECISION SYSTEMS — Helix Aquarium Arena
-- cure-S3 Story Framework | GTA V / FiveM
-- ジャイロスコープ鑑賞UI × 魚たちの螺旋レース会場
--
-- ACT STRUCTURE:
--   Act 1 — 天城アクアリアム発見 (Amagi Aquarium Discovery)
--   Act 2 — QPU 12門ゲート (12-Node Spiral Gates)
--   Act 3 — 螺旋レース決着 (Helix Race Finale)
--
-- CAST:
--   C.E.O  タツノオトシゴ (Seahorse) — white  — KERNEL lead node 0
--   C.I.O  クリオネ       (Clione)   — pink   — KERNEL lead node 2
--   QPU Gate markers × 12 (blip ring at AMAGI coords)

local AMAGI_BONUS  = 0.820
local QPU_NODES    = 12
local GATE_RADIUS  = 80.0   -- metres, spiral gate ring
local GATE_HEIGHT  = 3.0    -- z-offset per gate (spiral climb)

-- Alamo Sea coordinates as stand-in for Amagi underwater field
-- Replace with Pacific Ocean coords for final release (cure-S3)
local AMAGI_ORIGIN = vector3(1204.98, -1407.62, 36.59)

local helixActive  = false
local gates        = {}
local npcCEO       = nil
local npcCIO       = nil
local blips        = {}

-- ----------------------------------------------------------------
-- QPU Gate: 12 checkpoints arranged in an ascending spiral
-- ----------------------------------------------------------------
local function spawnGates()
  for i = 0, QPU_NODES - 1 do
    local angle = (i / QPU_NODES) * 2 * math.pi
    local x = AMAGI_ORIGIN.x + math.cos(angle) * GATE_RADIUS
    local y = AMAGI_ORIGIN.y + math.sin(angle) * GATE_RADIUS
    local z = AMAGI_ORIGIN.z + (i * GATE_HEIGHT)

    -- Checkpoint blip
    local blip = AddBlipForCoord(x, y, z)
    SetBlipSprite(blip, 38)         -- ring icon
    SetBlipScale(blip, 0.7)
    SetBlipColour(blip, i % 2 == 0 and 3 or 23)  -- cyan / pink
    SetBlipAlpha(blip, 180)
    BeginTextCommandSetBlipName('STRING')
    AddTextComponentString(('QPU-Gate %d'):format(i))
    EndTextCommandSetBlipName(blip)

    table.insert(blips, blip)
    table.insert(gates, { x=x, y=y, z=z, index=i, passed=false })
  end

  -- AMAGI field blip (anchor)
  local anchor = AddBlipForCoord(AMAGI_ORIGIN.x, AMAGI_ORIGIN.y, AMAGI_ORIGIN.z)
  SetBlipSprite(anchor, 442)        -- star
  SetBlipScale(anchor, 1.0)
  SetBlipColour(anchor, 2)          -- green
  BeginTextCommandSetBlipName('STRING')
  AddTextComponentString('AMAGI PRECISION — Helix Arena')
  EndTextCommandSetBlipName(anchor)
  table.insert(blips, anchor)
end

-- ----------------------------------------------------------------
-- C.E.O (seahorse) and C.I.O (clione) NPC spawning
-- Using PED namespace natives
-- ----------------------------------------------------------------
local function spawnCast()
  local ceoModel = GetHashKey('a_m_m_malibu_01')  -- placeholder
  local cioModel = GetHashKey('a_f_y_bevhills_01') -- placeholder

  RequestModel(ceoModel)
  RequestModel(cioModel)
  Citizen.Wait(500)

  local ox, oy, oz = AMAGI_ORIGIN.x, AMAGI_ORIGIN.y, AMAGI_ORIGIN.z + 2.0

  npcCEO = CreatePed(4, ceoModel, ox - 2.0, oy, oz, 0.0, false, true)
  SetPedAsCop(npcCEO, true)
  SetEntityInvincible(npcCEO, true)
  SetPedCanBeTargetted(npcCEO, false)
  -- White outfit marker
  SetPedComponentVariation(npcCEO, 1, 0, 0, 0)

  npcCIO = CreatePed(4, cioModel, ox + 2.0, oy, oz, 0.0, false, true)
  SetEntityInvincible(npcCIO, true)
  SetPedCanBeTargetted(npcCIO, false)
  -- Pink tint marker (using props)
  SetPedComponentVariation(npcCIO, 1, 1, 0, 0)

  -- Blips for the cast
  local bCEO = AddBlipForEntity(npcCEO)
  SetBlipSprite(bCEO, 1)
  SetBlipColour(bCEO, 4)  -- white
  BeginTextCommandSetBlipName('STRING')
  AddTextComponentString('C.E.O タツノオトシゴ')
  EndTextCommandSetBlipName(bCEO)

  local bCIO = AddBlipForEntity(npcCIO)
  SetBlipSprite(bCIO, 1)
  SetBlipColour(bCIO, 23) -- pink
  BeginTextCommandSetBlipName('STRING')
  AddTextComponentString('C.I.O クリオネ')
  EndTextCommandSetBlipName(bCIO)

  table.insert(blips, bCEO)
  table.insert(blips, bCIO)
end

-- ----------------------------------------------------------------
-- Gyroscope HUD overlay (cure-S3 placeholder)
-- DrawRect + DrawSprite spiral indicator
-- ----------------------------------------------------------------
local function drawGyroscopeHUD(clockData)
  if not clockData then return end

  local cx, cy = 0.85, 0.5  -- HUD position (right side)
  local r = 0.08             -- radius in screen units

  -- Outer ring
  DrawRect(cx, cy, r * 2.2, r * 2.2, 0, 230, 200, 60)

  -- BPM arc indicator (seconds hand derived from clock)
  local secAngle = (clockData.seconds / 60.0) * math.pi * 2
  local hx = cx + math.cos(secAngle) * r
  local hy = cy + math.sin(secAngle) * r * 1.78  -- aspect correction
  DrawRect(hx, hy, 0.006, 0.01, 245, 197, 24, 200)

  -- MENTE readout
  local ms = ('MENTE:%.3f / BPM:%d'):format(clockData.mente or 0, clockData.bpm or 108)
  SetTextFont(4)
  SetTextScale(0.3, 0.3)
  SetTextColour(0, 230, 200, 200)
  BeginTextCommandDisplayText('STRING')
  AddTextComponentString(ms)
  EndTextCommandDisplayText(cx - 0.04, cy + r * 1.0)
end

-- ----------------------------------------------------------------
-- Story trigger zone check (proximity to AMAGI_ORIGIN)
-- ----------------------------------------------------------------
local function checkStoryTrigger()
  local player = PlayerPedId()
  local px, py, pz = GetEntityCoords(player, false)
  local dist = #(vector3(px, py, pz) - AMAGI_ORIGIN)

  if dist < 10.0 and not helixActive then
    -- Proximity notification
    SetTextFont(4)
    SetTextScale(0.4, 0.4)
    SetTextColour(255, 220, 100, 220)
    BeginTextCommandDisplayText('STRING')
    AddTextComponentString('[F7] AMAGI HELIX ARENA を起動')
    EndTextCommandDisplayText(0.5, 0.92)
  end

  if dist < 10.0 and IsControlJustPressed(0, 168) then  -- F7
    TriggerEvent('amagi:startHelix')
  end
end

-- ----------------------------------------------------------------
-- Events
-- ----------------------------------------------------------------
AddEventHandler('amagi:startHelix', function()
  if helixActive then return end
  helixActive = true
  spawnGates()
  spawnCast()

  -- Notify NUI
  SendNUIMessage({ type = 'HELIX_START', nodes = QPU_NODES, amagi = AMAGI_BONUS })

  -- Intro subtitle
  Citizen.SetTimeout(500, function()
    BeginTextCommandPrint('STRING')
    AddTextComponentString('~w~AMAGI PRECISION SYSTEMS\n~c~Helix Aquarium Arena — cure-S3 TBD')
    EndTextCommandPrint(5000, true)
  end)
end)

AddEventHandler('amagi:clockOpened', function()
  -- When QPU clock opens, show arena status in NUI
  SendNUIMessage({ type = 'ARENA_STATUS', active = helixActive, gates = #gates })
end)

-- ----------------------------------------------------------------
-- Teardown
-- ----------------------------------------------------------------
RegisterCommand('helixreset', function()
  for _, b in ipairs(blips) do RemoveBlip(b) end
  blips = {}
  gates = {}
  if npcCEO and DoesEntityExist(npcCEO) then DeleteEntity(npcCEO) end
  if npcCIO and DoesEntityExist(npcCIO) then DeleteEntity(npcCIO) end
  npcCEO, npcCIO = nil, nil
  helixActive = false
  SendNUIMessage({ type = 'HELIX_RESET' })
end, false)

-- ----------------------------------------------------------------
-- Main thread
-- ----------------------------------------------------------------
Citizen.CreateThread(function()
  while true do
    checkStoryTrigger()

    if helixActive then
      local clockData = exports['amagi_precision']:getClockData()
      drawGyroscopeHUD(clockData)
    end

    Citizen.Wait(0)
  end
end)
