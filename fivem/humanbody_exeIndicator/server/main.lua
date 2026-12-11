-- HbeI server
local evidenceLog = {}

RegisterNetEvent('hbei:evidenceUpdate', true)
AddEventHandler('hbei:evidenceUpdate', function(count, progress)
  local src = source
  evidenceLog[src] = { count = count, progress = progress, time = os.time() }
  -- Broadcast to all: investigation advancing
  TriggerClientEvent('ppc:collectEvidence', -1, 'remote_sync')
end)

RegisterCommand('hbeistatus', function(src)
  if src == 0 then
    for pid, v in pairs(evidenceLog) do
      print(('[HbeI] Player %d — evidence:%d progress:%.3f'):format(pid, v.count, v.progress))
    end
  end
end, true)
