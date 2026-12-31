#!/usr/bin/env node
// How long browsers keep what ghostaff.ai serves, asked of the Hosting emulator with the real
// firebase.json and a handful of stand-in files. The last matching rule wins there, so a rule
// added or moved can undo another without any error: this fails when it does.
//
//   pnpm check:cache
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const PORT = 5056; // not 5055: `emulators:start` may be running beside it
const HASH = '0123456789abcdef0123456789abcdef';
const FONT = `/app/assets/__node_modules/.pnpm/@expo-google-fonts+rubik@0.4.2/rubik/Rubik.${HASH}.ttf`;
const FOREVER = 'public, max-age=31536000, immutable';
const A_DAY = 'public, max-age=86400';

const CHECKS = [
  // path, status, Cache-Control
  [FONT, 200, FOREVER],
  [`/app/assets/assets/ghosts/base.${HASH}.png`, 200, FOREVER],
  [`/app/assets/assets/ghosts/base.${HASH}.glb`, 200, FOREVER],
  [`/app/_expo/static/js/web/entry-${HASH}.js`, 200, FOREVER],
  // The app's page, and the addresses it answers, are asked for on every visit.
  ['/app', 200, 'no-cache'],
  ['/app/index.html', 301, 'no-cache'],
  ['/app/decisiones', 200, 'no-cache'],
  // A name without a content hash can change under the same address.
  ['/app/assets/unhashed.ttf', 200, 'no-cache'],
  ['/app/favicon.ico', 200, A_DAY],
  ['/logo.png', 200, A_DAY],
  // A missing file is a 404, never the app's page.
  ['/app/assets/missing.ttf', 404, 'no-cache'],
  [`/app/assets/missing.${HASH}.ttf`, 404, null],
];

async function probe() {
  let failed = 0;
  for (const [path, status, cache] of CHECKS) {
    const res = await fetch(`http://127.0.0.1:${PORT}${path}`, { redirect: 'manual' });
    const got = res.headers.get('cache-control');
    const ok = res.status === status && (cache === null || got === cache);
    if (!ok) failed++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${path}: ${res.status}, ${got}${ok ? '' : ` (expected ${status}, ${cache ?? 'any'})`}`);
  }
  process.exit(failed ? 1 : 0);
}

function run() {
  const self = fileURLToPath(import.meta.url);
  const config = JSON.parse(readFileSync(join(dirname(self), '../firebase.json'), 'utf8'));
  config.emulators.hosting.port = PORT;
  const dir = mkdtempSync(join(tmpdir(), 'ghostaff-cache-'));
  try {
    writeFileSync(join(dir, 'firebase.json'), JSON.stringify(config));
    const files = CHECKS.filter(([path, status]) => status === 200 && /\.\w+$/.test(path)).map(([path]) => path);
    for (const path of [...files, '/index.html', '/app/index.html']) {
      const file = join(dir, config.hosting.public, path);
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, path);
    }
    // The same version deploy.yml publishes with.
    execFileSync(
      'npx',
      ['--yes', 'firebase-tools@15.2.1', 'emulators:exec', '--only', 'hosting', '--project', 'demo-ghostaff', `"${process.execPath}" "${self}" --probe`],
      { cwd: dir, stdio: 'inherit' },
    );
  } catch (error) {
    if (typeof error.status !== 'number') throw error;
    process.exitCode = 1;
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

if (process.argv[2] === '--probe') await probe();
else run();
