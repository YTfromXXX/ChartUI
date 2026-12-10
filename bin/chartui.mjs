#!/usr/bin/env node
// chartui: commands for researchers and educators. Local only: no network, nothing is uploaded. Writes only the file you name with --out.
import { readFileSync, writeFileSync } from 'node:fs';
import { KINDS, tubeMesh, toStl, equal, ruleNames, verifyLog } from '../lib/chartuiGeometry.mjs';

const HELP = `chartui <command>

  mesh <kind> [--samples N] [--radius R] [--sides S] [--turns T] --out file.stl
        Exact closed knot tube as binary STL. kinds: ${KINDS.join(', ')}.
        Feed the STL to mesh_meta.py (python -c "import mesh_meta") to make a signed .meshmeta.
  equal '<shapeA json>' '<shapeB json>' --rule <name> [--tol 1e-9]
        Is shape A "equal" to shape B under a NAMED rule? rules: ${ruleNames().join(', ')}.
        shapes: {"kind":"point","at":[x,y,z]} {"kind":"triangle","v":[[..],[..],[..]]} {"kind":"car","anchor":[x,y,z],"size":[l,w,h]}
        exit code 0 = equal, 1 = not equal, 2 = error
  slots    Print the slot policy (the first slot of each kind is free; later ones are paid).
  verify-log <file.jsonl> [--head <hex>]
        Check the hash chain of a digest log (digests only, no contents). --head catches cut-off ends.
  help     This text.
`;

function flags(argv) {
  const pos = [], f = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) { f[argv[i].slice(2)] = argv[i + 1]; i++; } else pos.push(argv[i]);
  }
  return { pos, f };
}
const die = (msg, code = 2) => { console.error('chartui: ' + msg); process.exit(code); };

try {
  const [cmd, ...rest] = process.argv.slice(2), { pos, f } = flags(rest);
  if (!cmd || cmd === 'help' || cmd === '--help') { console.log(HELP); }
  else if (cmd === 'mesh') {
    if (!pos[0] || !f.out) die('usage: chartui mesh <kind> --out file.stl');
    const m = tubeMesh(pos[0], { samples: +(f.samples ?? 240), radius: +(f.radius ?? 0.38), sides: +(f.sides ?? 16), turns: +(f.turns ?? 3) });
    writeFileSync(f.out, toStl(m));
    console.log(JSON.stringify({ kind: pos[0], triangles: m.triangles.length, vertices: m.vertices.length, volume: +m.volume.toFixed(6), clearance: +m.clearance.toFixed(4), selfIntersects: m.selfIntersects, maxSafeRadius: +m.maxSafeRadius.toFixed(4), out: f.out }));
  } else if (cmd === 'equal') {
    if (pos.length !== 2 || !f.rule) die('usage: chartui equal <shapeA> <shapeB> --rule <name>');
    const r = equal(JSON.parse(pos[0]), JSON.parse(pos[1]), f.rule, f.tol === undefined ? 1e-9 : +f.tol);
    console.log(JSON.stringify(r)); process.exit(r.equal ? 0 : 1);
  } else if (cmd === 'slots') {
    console.log(JSON.stringify({ free: { indicator: 1, benchmark: 1 }, rule: 'the first slot of each kind is free; the second and later are paid', for: { 'gemini-flash': 'gamers and benchmark users', 'sonnet-score-api': 'education and research' } }));
  } else if (cmd === 'verify-log') {
    if (!pos[0]) die('usage: chartui verify-log <file.jsonl>');
    const entries = readFileSync(pos[0], 'utf8').split('\n').filter((l) => l.trim()).map((l) => JSON.parse(l));
    console.log(JSON.stringify({ ok: true, ...verifyLog(entries, f.head) }));
  } else die(`unknown command '${cmd}'. Try: chartui help`);
} catch (e) { die(e.message); }
