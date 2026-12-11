fx_version 'cerulean'
game 'gta5'

author 'HDNA Browser — AMAGI PRECISION SYSTEMS'
description 'In-game company homepage browser | 5社ホームページ閲覧 | cure-S2-r58'
version '1.0.0'

client_scripts { 'client/main.lua' }
server_scripts { 'server/main.lua' }
ui_page        'html/index.html'

files {
  'html/index.html',
  'html/style.css',
  'html/script.js',
  'html/pages/amagi.html',
  'html/pages/hbei.html',
  'html/pages/idm.html',
  'html/pages/updoll.html',
  'html/pages/fairylife.html',
}

lua54 'yes'
dependency '/server:7290'
