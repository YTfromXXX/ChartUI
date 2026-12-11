-- UpDoll server
RegisterNetEvent('updoll:wigApplied', true)
AddEventHandler('updoll:wigApplied', function(role, wigName, tier)
  local src = source
  print(('[UpDoll] Player %d | %s applied "%s" (tier %d)'):format(src, role, wigName, tier))
end)
