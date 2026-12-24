#!/usr/bin/env node
// What build-with-app.sh does after the app's export, run for real over a stand-in app that only writes
// down what is called: every step runs, in order, on dist/app, and any that fails stops the build,
// which is what stops the deploy.
//
//   pnpm check:build
import { spawnSync } from 'node:child_process';
import { chmodSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'build-with-app.sh');
// The packages go to their file first, so the other two look at what visitors will download.
const STEPS = ['pnpm build', 'pnpm export:web:hosted', 'finish-web-build', 'check-first-load', 'smoke-web-build'];

/** Runs the build with the step `broken` failing: what was called, and whether the build came out well. */
function build(broken, code = '') {
  const dir = mkdtempSync(join(tmpdir(), 'ghostaff-build-'));
  try {
    const log = join(dir, 'log');
    const put = (path, text) => {
      mkdirSync(dirname(join(dir, path)), { recursive: true });
      writeFileSync(join(dir, path), text);
    };
    mkdirSync(join(dir, 'web/scripts'), { recursive: true });
    copyFileSync(SCRIPT, join(dir, 'web/scripts/build-with-app.sh'));
    put('app/apps/mobile/app.config.ts', '');
    for (const step of STEPS.slice(2)) {
      put(
        `app/apps/mobile/scripts/${step}.mjs`,
        `import { appendFileSync } from 'node:fs';
appendFileSync(${JSON.stringify(log)}, ['${step}', ...process.argv.slice(2)].join(' ') + '\\n');
process.exit(${step === broken ? 1 : 0});\n`,
      );
    }
    put(
      'bin/pnpm',
      `#!/usr/bin/env bash
step="pnpm \${!#}"
echo "$step" >> '${log}'
if [ "$step" = 'pnpm export:web:hosted' ]; then
  mkdir -p "$OUT/_expo" && touch "$OUT/index.html" && echo '${code}' > "$OUT/_expo/entry.js"
fi
[ "$step" != '${broken}' ]\n`,
    );
    put('bin/git', '#!/usr/bin/env bash\n');
    // The stand-in app has no keys: the look for one finds it, and every other search is a real one.
    put('bin/grep', `#!/usr/bin/env bash\n[[ "$*" == *SUPABASE_ANON_KEY_BETA* ]] || PATH='${process.env.PATH}' exec grep "$@"\n`);
    for (const bin of ['pnpm', 'git', 'grep']) chmodSync(join(dir, 'bin', bin), 0o755);

    const { status } = spawnSync('bash', [join(dir, 'web/scripts/build-with-app.sh'), join(dir, 'app')], {
      env: { ...process.env, PATH: join(dir, 'bin') + delimiter + process.env.PATH },
    });
    const calls = existsSync(log) ? readFileSync(log, 'utf8').trim().split('\n') : [];
    return { ok: status === 0, calls: calls.map((c) => c.replace(join(dir, 'web/dist/app'), 'dist/app')) };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

const expected = STEPS.map((step) => (step.startsWith('pnpm') ? step : `${step} dist/app`));
let failed = 0;
function expect(what, { ok, calls }, wantOk, wantCalls) {
  const good = ok === wantOk && calls.join() === wantCalls.join();
  if (!good) failed++;
  console.log(`${good ? 'ok  ' : 'FAIL'} ${what}${good ? '' : `: the build ${ok ? 'passed' : 'failed'} after [${calls.join(', ')}], expected it to ${wantOk ? 'pass' : 'fail'} after [${wantCalls.join(', ')}]`}`);
}
expect('every step runs, in order', build(), true, expected);
STEPS.forEach((step, i) => expect(`${step} failing stops the build`, build(step), false, expected.slice(0, i + 1)));
expect('an app that talks to a local Supabase stops the build', build(undefined, 'http://127.0.0.1:54321'), false, expected.slice(0, 4));
process.exit(failed ? 1 : 0);
