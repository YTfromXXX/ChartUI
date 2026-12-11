fx_version 'cerulean'
game 'gta5'

author 'Human body exe Indicator (HbeI) — AMAGI_BONUS=0.820'
description 'Body status exe overlay | ハニーバニー investigation progress | PPC role: HoneyBunny'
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
