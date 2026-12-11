-- HDNA Browser — in-game company homepage viewer
-- cure-S2-r58 | F6 / /hdna

local visible = false

local BOOKMARKS = {
  { id='amagi',    url='hdna://amagi-precision.qpu',    label='AMAGI PRECISION', icon='⚙' },
  { id='hbei',     url='hdna://humanbody-exe.ind',      label='HbeI',            icon='◈' },
  { id='idm',      url='hdna://idm-club.catalog',       label='IDM CATALOG',     icon='♫' },
  { id='updoll',   url='hdna://up-doll.ai',             label='UpDoll',          icon='✦' },
  { id='fairylife',url='hdna://fairylife.hb',           label='Fairylife',       icon='🌸' },
}

local function toggle()
  visible = not visible
  SetNuiFocus(visible, visible)
  SendNUIMessage({ type='TOGGLE', visible=visible, bookmarks=BOOKMARKS })
end

RegisterCommand('hdna', function() toggle() end, false)
RegisterKeyMapping('hdna', 'HDNA Browser', 'keyboard', 'F6')

RegisterNUICallback('close',    function(_, cb) visible=false; SetNuiFocus(false,false); SendNUIMessage({type='TOGGLE',visible=false}); cb({}) end)
RegisterNUICallback('navigate', function(d, cb) SendNUIMessage({type='NAVIGATE', page=d.page}); cb({}) end)

-- Investor's mode: notify other resources when HDNA opened
AddEventHandler('hdna:investorView', function(page)
  TriggerEvent('ppc:investorArrived', page)
end)
