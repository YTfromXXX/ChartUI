-- HDNA Browser server
RegisterNetEvent('hdna:pageVisited', true)
AddEventHandler('hdna:pageVisited', function(page)
  print(('[HDNA] Player %d visited: %s'):format(source, page))
end)
