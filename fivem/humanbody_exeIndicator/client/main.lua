-- HbeI — Human body exe Indicator
-- PPC Role: ハニーバニー (HoneyBunny) | Famidance: flow | FIKU: CIRCLE
-- Tracks investigation_progress, body vitals, evidence count

local AMAGI_BONUS = 0.820
local ROLE = 'honeybunny'

local hbei = {
  visible   = false,
  health    = 200,
  stamina   = 100.0,
  armor     = 0,
  progress  = 0.0,   -- investigation progress [0..1]
  evidence  = 0,     -- evidence items collected
  mente     = 0.0,   -- MENTE score
  fiku      = 'CIRCLE',
}

-- citizenfx/natives used:
-- GET_ENTITY_HEALTH (ENTITY namespace)
-- GET_PED_ARMOUR   (PED namespace)
-- https://docs.fivem.net/natives/?_0xEEF059FAD016D209  GIVE_PED_ARMOUR
-- Note: stamina read via GetPlayerStamina (CFX namespace in fivem source)

local function readVitals()
  local ped = PlayerPedId()
  hbei.health  = GetEntityHealth(ped)
  hbei.armor   = GetPedArmour(ped)
  -- Stamina: 0–100 (CFX native)
  hbei.stamina = math.floor(GetPlayerStamina(PlayerId()) * 100) / 100
  -- MENTE from amagi_precision if loaded
  local ok, data = pcall(function()
    return exports['amagi_precision']:getClockData()
  end)
  if ok and data then hbei.mente = data.mente end
  -- investigation_progress += AMAGI_BONUS * 0.001 per tick when moving
  if IsEntityMoving(ped) then
    hbei.progress = math.min(1.0, hbei.progress + AMAGI_BONUS * 0.0004)
  end
end

local function pushNUI()
  SendNUIMessage({
    type     = 'HBEI_UPDATE',
    health   = hbei.health,
    stamina  = hbei.stamina,
    armor    = hbei.armor,
    progress = hbei.progress,
    evidence = hbei.evidence,
    mente    = hbei.mente,
    fiku     = hbei.fiku,
    role     = ROLE,
  })
end

local function toggleHbeI()
  hbei.visible = not hbei.visible
  SetNuiFocus(hbei.visible, hbei.visible)
  SendNUIMessage({ type = 'TOGGLE', visible = hbei.visible })
end

Citizen.CreateThread(function()
  while true do
    readVitals()
    if hbei.visible then pushNUI() end
    -- HUD bar always visible (mini overlay)
    SendNUIMessage({
      type     = 'HBEI_MINI',
      progress = hbei.progress,
      evidence = hbei.evidence,
    })
    Citizen.Wait(500)
  end
end)

-- Evidence pickup event (triggered by Fairylife or mapnav)
AddEventHandler('ppc:collectEvidence', function(item)
  hbei.evidence = hbei.evidence + 1
  hbei.progress = math.min(1.0, hbei.progress + 0.08)
  TriggerServerEvent('hbei:evidenceUpdate', hbei.evidence, hbei.progress)
  SendNUIMessage({ type = 'EVIDENCE_FLASH', item = item, count = hbei.evidence })
end)

-- Role broadcast
AddEventHandler('ppc:roleQuery', function()
  TriggerEvent('ppc:roleResponse', ROLE, hbei.progress, hbei.mente)
end)

RegisterCommand('hbei', function() toggleHbeI() end, false)
RegisterKeyMapping('hbei', 'HbeI Body Indicator', 'keyboard', 'F10')

RegisterNUICallback('close', function(_, cb)
  hbei.visible = false
  SetNuiFocus(false, false)
  SendNUIMessage({ type = 'TOGGLE', visible = false })
  cb({})
end)

exports('getProgress', function() return hbei.progress end)
exports('getEvidence', function() return hbei.evidence end)
