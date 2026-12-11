-- AMAGI PRECISION SYSTEMS — Server
-- cure-S2-r58

local playerClocks = {}

-- Sync clock data from client
RegisterNetEvent('amagi:syncClock', true)
AddEventHandler('amagi:syncClock', function(data)
  local src = source
  playerClocks[src] = data
end)

-- Broadcast helix arena start to all clients
RegisterNetEvent('amagi:broadcastHelix', true)
AddEventHandler('amagi:broadcastHelix', function()
  TriggerClientEvent('amagi:startHelix', -1)
end)

AddEventHandler('playerDropped', function()
  local src = source
  playerClocks[src] = nil
end)

-- Debug: print clock data
RegisterCommand('amagistatus', function(src)
  if src == 0 then
    for pid, data in pairs(playerClocks) do
      print(('[AMAGI] Player %d — %02d:%02d:%02d | MENTE:%.3f | BPM:%d'):format(
        pid, data.hours or 0, data.minutes or 0, data.seconds or 0,
        data.mente or 0, data.bpm or 108))
    end
  end
end, true)
