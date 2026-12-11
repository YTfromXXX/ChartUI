fx_version 'cerulean'
game 'gta5'

author 'UpDoll — AI Wig Generator | AMAGI PRECISION SYSTEMS'
description 'AI wig & appearance generator | スーパーニンジャ identity swap | PED component natives'
version '1.0.0'

client_scripts { 'client/main.lua' }
server_scripts { 'server/main.lua' }
ui_page        'html/index.html'

files {
  'html/index.html',
  'html/style.css',
  'html/script.js',
}

lua54 'yes'
dependency '/server:7290'
