-- IDM Club Catalog — server
local coverLog = {}

RegisterNetEvent('idm:coverActivated', true)
AddEventHandler('idm:coverActivated', function(role, club, cover)
  local src = source
  coverLog[src] = { role=role, club=club, cover=cover, time=os.time() }
  print(('[IDM] Player %d activated cover "%s" at %s'):format(src, cover, club))
end)

RegisterCommand('idmstatus', function(src)
  if src == 0 then
    for pid, v in pairs(coverLog) do
      print(('[IDM] %d | %s | %s | %s'):format(pid, v.role, v.cover, v.club))
    end
  end
end, true)
