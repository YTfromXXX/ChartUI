-- IDM Club Catalog
-- PPC Role: スーパーニンジャ (SuperNinja) | Famidance: freezing | FIKU: SPIRAL
-- Club venues as cover identities; BPM-synced transceiver window

local ROLE = 'superninja'
local visible = false

-- Club catalog data: venue → Famidance style → BPM → cover identity tier
local CLUBS = {
  { name='MIRROR MAZE',   style='freezing', bpm=132, cover='DJ STAFF',    tier=1 },
  { name='BINARY GARDEN', style='tutting',  bpm=118, cover='SOUND TECH',  tier=2 },
  { name='PHASE ZERO',    style='power',    bpm=140, cover='PROMOTER',    tier=2 },
  { name='HELIX LOUNGE',  style='breakdance',bpm=126,cover='BARTENDER',   tier=3 },
  { name='AMAGI BEAT',    style='isolation',bpm=108, cover='MANAGER',     tier=4 },
}

local activeClub = nil
local coverActive = false
local transceiverOpen = false

local function toggleCatalog()
  visible = not visible
  SetNuiFocus(visible, visible)
  SendNUIMessage({ type='TOGGLE', visible=visible })
  if visible then
    SendNUIMessage({ type='CATALOG_LOAD', clubs=CLUBS, role=ROLE })
  end
end

-- スーパーニンジャ: activate cover at a club
local function activateCover(clubIndex)
  activeClub = CLUBS[clubIndex]
  if not activeClub then return end
  coverActive = true
  TriggerServerEvent('idm:coverActivated', ROLE, activeClub.name, activeClub.cover)
  SendNUIMessage({ type='COVER_ON', club=activeClub })
  -- Notify UpDoll to match disguise
  TriggerEvent('ninja:coverChanged', activeClub.cover, activeClub.tier)
end

-- Transceiver window (スーパーニンジャ ↔ キラール link)
local function toggleTransceiver()
  transceiverOpen = not transceiverOpen
  SendNUIMessage({ type='TRANSCEIVER', open=transceiverOpen, club=activeClub })
end

-- HUD: show cover badge when active
Citizen.CreateThread(function()
  while true do
    if coverActive and activeClub then
      -- DrawText HUD showing current cover
      SetTextFont(4) SetTextScale(0.28, 0.28)
      SetTextColour(180, 100, 255, 200)
      BeginTextCommandDisplayText('STRING')
      AddTextComponentString(('[COVER] %s @ %s'):format(activeClub.cover, activeClub.name))
      EndTextCommandDisplayText(0.01, 0.94)
    end
    Citizen.Wait(0)
  end
end)

AddEventHandler('ppc:roleQuery', function()
  TriggerEvent('ppc:roleResponse', ROLE, coverActive and 1.0 or 0.0, activeClub and activeClub.bpm or 108)
end)

RegisterCommand('idmcatalog', function() toggleCatalog() end, false)
RegisterCommand('transceiver', function() toggleTransceiver() end, false)
RegisterKeyMapping('idmcatalog', 'IDM Club Catalog', 'keyboard', 'F11')

RegisterNUICallback('close',           function(_, cb) visible=false; SetNuiFocus(false,false); SendNUIMessage({type='TOGGLE',visible=false}); cb({}) end)
RegisterNUICallback('selectClub',      function(d, cb) activateCover(tonumber(d.index)); cb({}) end)
RegisterNUICallback('openTransceiver', function(_, cb) toggleTransceiver(); cb({}) end)

exports('getCoverData',   function() return activeClub end)
exports('isCoverActive',  function() return coverActive end)
