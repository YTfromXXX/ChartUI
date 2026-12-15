-- FiveM Resource Manifest
-- FIKU · GTA Fairy Bridge
-- Place this folder inside your FiveM server's resources/ directory
-- then add: start gta-fairy-bridge  to server.cfg

fx_version 'cerulean'
game 'gta5'

name        'gta-fairy-bridge'
description 'FIKU GameBridge — streams GTA state to Lion Browser via WebSocket :7331'
version     '0.1.0'

client_scripts { 'client.lua' }
server_scripts { 'server.lua' }
