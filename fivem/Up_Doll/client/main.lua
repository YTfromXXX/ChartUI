-- UpDoll — AI Wig Generator
-- PPC Role: スーパーニンジャ identity swap tool
-- citizenfx/natives: SET_PED_COMPONENT_VARIATION, SET_PED_PROP_INDEX
-- https://docs.fivem.net/natives/?_0x262B14F48D29DE80  SET_PED_COMPONENT_VARIATION
-- https://docs.fivem.net/natives/?_0x93376B65A266EB5F  SET_PED_PROP_INDEX

local ROLE = 'superninja'
local visible = false

-- Wig catalog: each entry maps to PED component/prop indices
-- Component 2 = hair, Prop 0 = hat/hair prop
local WIG_CATALOG = {
  { id=1, name='SAKURA WAVE',  color='#ff9fdf', comp={2,0,0,0},  prop={0,8,0},   cover_tier=1 },
  { id=2, name='SHADOW CUT',   color='#a06dff', comp={2,1,0,0},  prop={0,10,0},  cover_tier=2 },
  { id=3, name='GOLD STREAM',  color='#f5c518', comp={2,2,0,0},  prop={0,15,0},  cover_tier=2 },
  { id=4, name='CYBER TWIN',   color='#00e5cc', comp={2,4,0,0},  prop={0,0,0},   cover_tier=3 },
  { id=5, name='WHITE NOBLE',  color='#ffffff', comp={2,5,0,0},  prop={0,2,0},   cover_tier=4 },
  { id=6, name='NINJA DARK',   color='#2a1a4a', comp={2,7,0,0},  prop={0,0xffff,0},cover_tier=3 }, -- no hat
}

local activeWig = nil
local originalComp = nil

-- Save original appearance before swap
local function saveOriginal()
  local ped = PlayerPedId()
  originalComp = {
    GetPedDrawableVariation(ped, 2),
    GetPedTextureVariation(ped, 2),
    GetPedPropIndex(ped, 0),
    GetPedPropTextureIndex(ped, 0),
  }
end

-- Apply wig using PED natives
local function applyWig(wig)
  if not originalComp then saveOriginal() end
  local ped = PlayerPedId()
  SetPedComponentVariation(ped, 2, wig.comp[1], wig.comp[2], wig.comp[3])
  if wig.prop[1] == 0xffff then
    ClearPedProp(ped, 0)
  else
    SetPedPropIndex(ped, 0, wig.prop[1], wig.prop[2], wig.prop[3])
  end
  activeWig = wig
  TriggerServerEvent('updoll:wigApplied', ROLE, wig.name, wig.cover_tier)
  SendNUIMessage({ type='WIG_APPLIED', wig=wig })
  -- Notify IDM Club to match cover tier
  TriggerEvent('ninja:coverChanged', 'UPDOLL_MATCH', wig.cover_tier)
end

-- Restore original appearance
local function restoreOriginal()
  if not originalComp then return end
  local ped = PlayerPedId()
  SetPedComponentVariation(ped, 2, originalComp[1], originalComp[2], 0)
  if originalComp[3] >= 0 then
    SetPedPropIndex(ped, 0, originalComp[3], originalComp[4], true)
  else
    ClearPedProp(ped, 0)
  end
  activeWig = nil
  SendNUIMessage({ type='WIG_RESTORED' })
end

local function togglePanel()
  visible = not visible
  SetNuiFocus(visible, visible)
  SendNUIMessage({ type='TOGGLE', visible=visible })
  if visible then
    SendNUIMessage({ type='CATALOG_LOAD', wigs=WIG_CATALOG, active=activeWig })
  end
end

-- Listen for cover change from IDM Catalog
AddEventHandler('ninja:coverChanged', function(cover, tier)
  -- Auto-suggest wig based on tier
  local suggest = WIG_CATALOG[math.min(tier, #WIG_CATALOG)]
  SendNUIMessage({ type='WIG_SUGGEST', wig=suggest, reason=cover })
end)

AddEventHandler('ppc:roleQuery', function()
  TriggerEvent('ppc:roleResponse', ROLE, activeWig and 1.0 or 0.0, activeWig and activeWig.id or 0)
end)

RegisterCommand('updoll', function() togglePanel() end, false)
RegisterKeyMapping('updoll', 'UpDoll Wig Generator', 'keyboard', 'F12')

RegisterNUICallback('close',    function(_, cb) visible=false; SetNuiFocus(false,false); SendNUIMessage({type='TOGGLE',visible=false}); cb({}) end)
RegisterNUICallback('applyWig', function(d, cb) local w=WIG_CATALOG[tonumber(d.id)]; if w then applyWig(w) end; cb({}) end)
RegisterNUICallback('restore',  function(_, cb) restoreOriginal(); cb({}) end)

exports('getActiveWig', function() return activeWig end)
