-- Fairylife — ハニーバニー Task Companion
-- PPC Role: HoneyBunny | Famidance: flow | FIKU: CIRCLE
-- Task list + fairy particle companion + evidence cross-link to HbeI

local ROLE = 'honeybunny'
local visible = false
local AMAGI_BONUS = 0.820

-- Task definitions (PPC investigation phase)
local TASKS = {
  { id=1, name='監視カメラ確認',      phase='ACTION',  done=false, evidence='CAMERA_LOG' },
  { id=2, name='スパイへの接触',       phase='ACTION',  done=false, evidence='CONTACT_ID' },
  { id=3, name='身分証の照合',         phase='MEETING', done=false, evidence='ID_MATCH'   },
  { id=4, name='トランシーバー傍受',   phase='MEETING', done=false, evidence='SIGNAL_LOG' },
  { id=5, name='キラールの動線記録',   phase='UPDATE',  done=false, evidence='KIRA_PATH'  },
  { id=6, name='ノートの受け渡し追跡', phase='UPDATE',  done=false, evidence='NOTE_TRACE' },
}

local fairyPos   = { x=0.88, y=0.6 }  -- HUD fairy companion position
local fairyPhase = 0.0

-- Fairy companion draw (DrawSprite placeholder, using DrawRect as stand-in)
local function drawFairyCompanion()
  -- Fairy orb
  local px, py = fairyPos.x, fairyPos.y + math.sin(fairyPhase) * 0.025
  DrawRect(px, py, 0.012, 0.022, 255, 200, 230, 180)
  -- Glow ring
  DrawRect(px, py, 0.018, 0.032, 255, 159, 223, 60)
  -- Wings (two small rects)
  DrawRect(px - 0.012, py - 0.004, 0.009, 0.013, 220, 240, 255, 100)
  DrawRect(px + 0.012, py - 0.004, 0.009, 0.013, 220, 240, 255, 100)
  fairyPhase = fairyPhase + 0.04
end

local function pushTasks()
  local done = 0
  for _, t in ipairs(TASKS) do if t.done then done = done + 1 end end
  SendNUIMessage({
    type  = 'FAIRY_UPDATE',
    tasks = TASKS,
    done  = done,
    total = #TASKS,
  })
end

local function completeTask(taskId)
  local t = TASKS[taskId]
  if not t or t.done then return end
  t.done = true
  TriggerEvent('ppc:collectEvidence', t.evidence)
  TriggerServerEvent('fairylife:taskDone', ROLE, t.name, t.phase)
  pushTasks()
end

local function togglePanel()
  visible = not visible
  SetNuiFocus(visible, visible)
  SendNUIMessage({ type='TOGGLE', visible=visible })
  if visible then pushTasks() end
end

-- PPC phase event handler
AddEventHandler('ppc:phaseChange', function(phase)
  SendNUIMessage({ type='PHASE_CHANGE', phase=phase })
end)

Citizen.CreateThread(function()
  while true do
    drawFairyCompanion()
    Citizen.Wait(0)
  end
end)

Citizen.CreateThread(function()
  while true do
    if visible then pushTasks() end
    Citizen.Wait(2000)
  end
end)

AddEventHandler('ppc:roleQuery', function()
  local done = 0
  for _, t in ipairs(TASKS) do if t.done then done = done + 1 end end
  TriggerEvent('ppc:roleResponse', ROLE, done / #TASKS, done)
end)

RegisterCommand('fairylife', function() togglePanel() end, false)
RegisterKeyMapping('fairylife', 'Fairylife Companion', 'keyboard', 'F8')

RegisterNUICallback('close',        function(_, cb) visible=false; SetNuiFocus(false,false); SendNUIMessage({type='TOGGLE',visible=false}); cb({}) end)
RegisterNUICallback('completeTask', function(d, cb) completeTask(tonumber(d.id)); cb({}) end)
