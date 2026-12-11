-- Fairylife server
RegisterNetEvent('fairylife:taskDone', true)
AddEventHandler('fairylife:taskDone', function(role, taskName, phase)
  local src = source
  print(('[Fairylife] Player %d | %s completed "%s" [%s]'):format(src, role, taskName, phase))
  TriggerClientEvent('ppc:phaseChange', -1, phase)
end)
