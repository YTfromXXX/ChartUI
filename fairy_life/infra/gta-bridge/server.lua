-- FIKU · GTA Fairy Bridge — Server Script
-- Receives state events from client.lua
-- Forwards to Node.js bridge via HTTP POST to :7331/update

local BRIDGE_URL = 'http://localhost:7331/update'

-- Money cache (server-side, since GetEntityMoney is unreliable client-side)
local playerMoney = {}

-- Receive state from client and forward to bridge
RegisterNetEvent('fairy:updateState')
AddEventHandler('fairy:updateState', function(state)
    local src = source

    -- Attach server-side data
    state.playerId  = GetPlayerIdentifier(src, 0) or ('player_' .. src)
    state.playerName= GetPlayerName(src)
    state.ping      = GetPlayerPing(src)

    -- Money via account (more reliable than client-side)
    local ped = GetPlayerPed(src)
    if ped and ped ~= 0 then
        state.money = GetEntityMoney(ped)
        playerMoney[src] = state.money
    else
        state.money = playerMoney[src] or 0
    end

    -- HTTP POST to Node.js bridge
    PerformHttpRequest(BRIDGE_URL,
        function(statusCode, responseText, headers)
            if statusCode ~= 200 then
                -- Bridge may not be running — silent fail
            end
        end,
        'POST',
        json.encode(state),
        { ['Content-Type'] = 'application/json' }
    )
end)

-- Clean up on player drop
AddEventHandler('playerDropped', function(reason)
    local src = source
    playerMoney[src] = nil

    PerformHttpRequest(BRIDGE_URL,
        function() end,
        'POST',
        json.encode({ type = 'player_drop', playerId = GetPlayerIdentifier(src, 0), reason = reason }),
        { ['Content-Type'] = 'application/json' }
    )
end)

print('^2[FIKU]^0 GTA Fairy Bridge loaded — forwarding to ' .. BRIDGE_URL)
