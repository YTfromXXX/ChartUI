fx_version 'cerulean'
game 'gta5'

author 'IDM Club Catalog — AMAGI PRECISION SYSTEMS'
description 'Intelligent Dance Music club browser | スーパーニンジャ cover identity | PPC role: NightSafari'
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
