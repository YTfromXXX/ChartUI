fx_version 'cerulean'
game 'gta5'

author 'AMAGI PRECISION SYSTEMS — cure-S2-r58'
description 'QPU Digital Clock × Helix Aquarium Arena | AMAGI_BONUS=0.820 | 12-node topology'
version '1.0.0'

-- MetaEditor5 compatible manifest
-- QPU_NODES=12 | QPU_EDGES=[[0,2],[1,4],[2,7],[3,8],[5,10],[6,11]]
-- KERNEL_INSTANCES=[0,2,4,6,8,10,1]

client_scripts {
  'client/clock.lua',
  'client/helix.lua',
}

server_scripts {
  'server/main.lua',
}

ui_page 'html/index.html'

files {
  'html/index.html',
  'html/style.css',
  'html/script.js',
}

lua54 'yes'

dependency '/server:7290'
