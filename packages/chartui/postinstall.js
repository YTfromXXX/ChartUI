#!/usr/bin/env node
'use strict';
const c = {
  reset: '\x1b[0m',
  cyan:  '\x1b[36m',
  green: '\x1b[32m',
  purple:'\x1b[35m',
  yellow:'\x1b[33m',
  gray:  '\x1b[90m',
  white: '\x1b[97m',
  bold:  '\x1b[1m',
};
const art = `
${c.cyan}${c.bold}  ██████╗██╗  ██╗ █████╗ ██████╗ ████████╗██╗   ██╗██╗${c.reset}
${c.cyan}${c.bold} ██╔════╝██║  ██║██╔══██╗██╔══██╗╚══██╔══╝██║   ██║██║${c.reset}
${c.cyan}${c.bold} ██║     ███████║███████║██████╔╝   ██║   ██║   ██║██║${c.reset}
${c.cyan}${c.bold} ██║     ██╔══██║██╔══██║██╔══██╗   ██║   ██║   ██║██║${c.reset}
${c.cyan}${c.bold} ╚██████╗██║  ██║██║  ██║██║  ██║   ██║   ╚██████╔╝██║${c.reset}
${c.cyan}${c.bold}  ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝    ╚═════╝ ╚═╝${c.reset}

${c.purple}  Sig2 × Pinkpop-OS  UI Library   v0.1.0${c.reset}
${c.gray}  ──────────────────────────────────────────────────${c.reset}
${c.yellow}  ◉ HDNABrowser   QPU orbital circuit map${c.reset}
${c.yellow}  ◉ MillWatch     Neon gear ring ×12${c.reset}
${c.yellow}  ◉ MenteBar      φ×√2 四天王 score tracker${c.reset}
${c.yellow}  ◉ SystemStatus  Live system status panel${c.reset}
${c.yellow}  ◉ MetalSlotCard Space-receipt/1 display${c.reset}
${c.gray}  ──────────────────────────────────────────────────${c.reset}
${c.green}  MENTE ${c.white}φ×√2 ≈ 2.2882  ${c.cyan}S1 多聞天 · S2 増長天 · S3 持国天 · S4 広目天${c.reset}
${c.gray}  ──────────────────────────────────────────────────${c.reset}
${c.white}  import { HDNABrowser, MillWatch } from 'chartui'${c.reset}
${c.gray}  https://github.com/YTfromXXX/ChartUI${c.reset}
`;
process.stdout.write(art + '\n');
