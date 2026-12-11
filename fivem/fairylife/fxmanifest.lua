fx_version 'cerulean'
game 'gta5'

author 'Fairylife (フェアリーライフ) — AMAGI PRECISION SYSTEMS'
description 'ハニーバニー task companion | FIKU:CIRCLE | investigation_progress += 0.820/tick | fairy aesthetic'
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
