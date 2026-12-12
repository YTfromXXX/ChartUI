-- FIKU · GTA Fairy Bridge — Client Script
-- Reads GTA game state every POLL_MS milliseconds
-- Sends to server.lua via TriggerServerEvent
-- server.lua forwards to Node.js bridge on :7331

local POLL_MS = 5000  -- 5 seconds

-- Zone → Fairy Civilization mapping
-- Blaine County = 緑(自然) / Downtown LS = 赤(火) / Port = 青(水)
local ZONE_CIV = {
    AIRP  = 'green',  -- Airport
    ALAMO = 'green',  -- Alamo Sea
    ALTA  = 'red',    -- Alta (Downtown)
    ARMYB = 'red',    -- Armybase
    BANHAMC = 'green',-- Banham Canyon
    BEACH = 'blue',   -- Vespucci Beach
    BHAMCA = 'green', -- Banham Canyon
    BRADP = 'green',  -- Braddock Pass
    BRADT = 'green',  -- Braddock Tunnel
    Burton = 'red',   -- Burton
    CALAFB = 'green', -- Calafia Bridge
    CANNY = 'green',  -- Raton Canyon
    CCREAK = 'green', -- Cassidy Creek
    CHAMH = 'red',    -- Chamberlain Hills
    CHIL  = 'gold',   -- Vinewood Hills
    CHURC = 'green',  -- Stab City
    CMSW  = 'green',  -- Chiliad Mountain
    CYPRE = 'blue',   -- Cypress Flats
    DAVIS = 'purple', -- Davis
    DELBE = 'blue',   -- Del Perro Beach
    DELPE = 'blue',   -- Del Perro
    DOCKS = 'blue',   -- La Mesa
    DOWNTOWN = 'red', -- Downtown LS
    DTVINE = 'gold',  -- Downtown Vinewood
    ELBURRO = 'green',-- El Burro Heights
    ELYSIAN = 'blue', -- Elysian Island
    GALFISH = 'blue', -- Galilee
    GRAPES = 'green', -- Grapeseed
    GREATC = 'green', -- Great Chaparral
    HARMO = 'green',  -- Harmony
    HAWICK = 'red',   -- Hawick
    HUMLAB = 'purple',-- Humane Labs
    ISHEIST = 'blue', -- Isheist
    JAIL  = 'purple', -- Prison
    KOREAT = 'red',   -- Little Seoul
    LACT  = 'blue',   -- Land Act Reservoir
    LAGO  = 'blue',   -- Lago Zancudo
    LDAM  = 'blue',   -- Land Act Dam
    LEGSQU = 'gold',  -- Legion Square
    LMESA = 'blue',   -- La Mesa
    LOSPUER = 'blue', -- La Puerta
    MIRR  = 'red',    -- Mirror Park
    MORN  = 'green',  -- Morningwood
    MTCHIL = 'green', -- Mt Chiliad
    MTGORDO = 'green',-- Mt Gordo
    MTJOSE = 'green', -- Mt Josiah
    MURRI = 'red',    -- Murrieta Heights
    NCHU  = 'green',  -- North Chumash
    NOOSE = 'purple', -- N.O.O.S.E.
    OCEANA = 'blue',  -- Pacific Ocean
    PALCOV = 'green', -- Paleto Cove
    PALETO = 'green', -- Paleto Bay
    PALFOR = 'green', -- Paleto Forest
    PALHIGH = 'green',-- Palomino Highlands
    PALMPOW = 'green',-- Palmer-Taylor
    PBLUFF = 'green', -- Pacific Bluffs
    PBOX  = 'purple', -- Pillbox Hill
    PEGASUS = 'blue', -- Pegasus World
    PERP  = 'blue',   -- Terminal
    PILLBO = 'purple',-- Pillbox Hill
    PLAYBCH = 'blue', -- Vespucci Canals
    POPPY = 'green',  -- Poppy Drive Camp
    PORTT = 'blue',   -- Terminal
    PUBOL = 'green',  -- Puerto Del Sol
    RANCHO = 'purple',-- Rancho
    RGLEN = 'green',  -- Richman Glen
    RICHM = 'gold',   -- Richman
    ROCKF = 'gold',   -- Rockford Hills
    RTRAK = 'purple', -- Racetrack
    SANAND = 'red',   -- San Andreas
    SANCHIA = 'blue', -- San Chianski
    SANDY = 'green',  -- Sandy Shores
    SKID  = 'purple', -- Strawberry
    SLAB  = 'green',  -- Stab City
    SLOAPARK = 'green',-- Slope Park
    STAD  = 'red',    -- Maze Bank Arena
    STRAW = 'purple', -- Strawberry
    TATAMO = 'green', -- Tataviam Mountains
    TERMINA = 'blue', -- Terminal
    TEXTI = 'red',    -- Textile City
    TONGVAH = 'green',-- Tongva Hills
    TONGVAV = 'blue', -- Tongva Valley
    VCANA = 'blue',   -- Vespucci Canals
    VESP  = 'blue',   -- Vespucci
    VINE  = 'gold',   -- Vinewood
    VINEW = 'gold',   -- East Vinewood
    WVINE = 'gold',   -- West Vinewood
    ZANCUDO = 'green',-- Zancudo River
    ZP_ORT = 'blue',  -- Offshore
    ZQ_UEQ = 'green', -- Quarry
    ZIGGYS = 'purple',-- Ziggy's
}

-- Collect and send game state
Citizen.CreateThread(function()
    while true do
        local ped      = PlayerPedId()
        local pid      = PlayerId()
        local pos      = GetEntityCoords(ped, true)
        local zone     = GetNameOfZone(pos.x, pos.y, pos.z)
        local health   = GetEntityHealth(ped)        -- 100-200 (100=dead, 200=full)
        local armour   = GetPedArmour(ped)            -- 0-100
        local wanted   = GetPlayerWantedLevel(pid)
        local inveh    = IsPedInAnyVehicle(ped, false)
        local vehName  = ''
        local vehSpeed = 0.0
        local vehClass = -1

        if inveh then
            local veh  = GetVehiclePedIsIn(ped, false)
            vehName    = GetDisplayNameFromVehicleModel(GetEntityModel(veh))
            vehSpeed   = GetEntitySpeed(veh) * 3.6  -- m/s → km/h
            vehClass   = GetVehicleClass(veh)
        end

        local state = {
            health     = health - 100,          -- normalize to 0-100
            armour     = armour,
            wanted     = wanted,
            x          = math.floor(pos.x),
            y          = math.floor(pos.y),
            z          = math.floor(pos.z),
            zone       = zone,
            civ        = ZONE_CIV[zone] or 'green',
            inVehicle  = inveh,
            vehName    = vehName,
            vehSpeedKmh= math.floor(vehSpeed),
            vehClass   = vehClass,
            playerCount= #GetActivePlayers(),
            timestamp  = GetGameTimer(),
        }

        TriggerServerEvent('fairy:updateState', state)
        Citizen.Wait(POLL_MS)
    end
end)

-- Notify player on connect
AddEventHandler('onClientGameTypeStart', function()
    TriggerEvent('chatMessage', 'FIKU', {0, 240, 140},
        'GameBridge active — Lion Browser :7331 connected')
end)
