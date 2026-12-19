/**
 * Read Google Search Console for ghostaff.ai: what people searched, which pages
 * they landed on, the sitemap's state, whether a URL is indexed, and one dated
 * reading of all of it for the SEO agent (`lectura`).
 *
 * Read-only by construction: the token carries only the `webmasters.readonly`
 * scope, so nothing here can submit, remove or change anything, whatever the
 * service account's permission on the property.
 *
 * Auth is service-account impersonation through gcloud; no key file exists.
 * `search-console-reader@ghostaff-prod` is a user on the `https://ghostaff.ai/`
 * property; a gcloud identity holding `roles/iam.serviceAccountTokenCreator` on it
 * mints a short-lived token as it. Who holds the grant: the `search-console` skill
 * (.agents/skills/search-console/SKILL.md).
 *
 * USAGE:
 *   node scripts/search-console.mjs queries [--days=28] [--nonbrand] [--brand] [--page=<url>] [--query=<text>] [--limit=50]
 *   node scripts/search-console.mjs pages   [--days=28] [--query=<text>] [--limit=50]
 *   node scripts/search-console.mjs sitemaps
 *   node scripts/search-console.mjs inspect <url>
 *   node scripts/search-console.mjs sites
 *   node scripts/search-console.mjs lectura [--days=28]      # one JSON with everything, for the SEO agent
 *
 *   --account=<email>  gcloud account that impersonates (default: $GSC_ACCOUNT, else
 *                      gcloud's active credentials: on Ghostaff's runner, the space's
 *                      Google Cloud account)
 *   --json             raw API response instead of the table
 */

import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

/** The URL-prefix property, verified by the meta tag in src/layouts/Base.astro (www redirects here). */
export const SITE = 'https://ghostaff.ai/';
export const ORIGIN = 'https://ghostaff.ai';
const SERVICE_ACCOUNT = 'search-console-reader@ghostaff-prod.iam.gserviceaccount.com';
const SCOPE = 'https://www.googleapis.com/auth/webmasters.readonly';
const API = 'https://searchconsole.googleapis.com';

/**
 * Brand spellings, typos included: a «non-brand» row matches none of them. Extend it when
 * a new typo shows up as a generic query. Not «ghost» alone: that is a generic word.
 */
export const BRAND_REGEX = '(?i)(ghostaf|ghost[ -]?staf|gostaf|ghosttaf|ghostsaf|gohstaf)';

/** Search Console data lags about two days; ending the range today only adds empty days. */
const DATA_LAG_DAYS = 2;
const DAY_MS = 86_400_000;

const isoDay = (date) => date.toISOString().slice(0, 10);

/**
 * The `searchAnalytics/query` body for one report.
 *
 * @param {{dimension: 'query'|'page', days: number, nonbrand?: boolean, brand?: boolean, page?: string|null, query?: string|null, now?: Date}} opts
 */
export function analyticsBody({ dimension, days, nonbrand = false, brand = false, page = null, query = null, now = new Date() }) {
  if (nonbrand && brand) throw new Error('--brand and --nonbrand exclude each other');
  const end = new Date(now.getTime() - DATA_LAG_DAYS * DAY_MS);
  const start = new Date(end.getTime() - (days - 1) * DAY_MS);
  const filters = [];
  if (nonbrand) filters.push({ dimension: 'query', operator: 'excludingRegex', expression: BRAND_REGEX });
  if (brand) filters.push({ dimension: 'query', operator: 'includingRegex', expression: BRAND_REGEX });
  if (page) filters.push({ dimension: 'page', operator: 'equals', expression: page });
  if (query) filters.push({ dimension: 'query', operator: 'contains', expression: query });
  return {
    startDate: isoDay(start),
    endDate: isoDay(end),
    dimensions: [dimension],
    rowLimit: 1000,
    ...(filters.length ? { dimensionFilterGroups: [{ groupType: 'and', filters }] } : {}),
  };
}

/** Totals of a report: clicks and impressions add up; position is weighted by impressions. */
export function totals(rows) {
  const impressions = rows.reduce((n, r) => n + r.impressions, 0);
  const clicks = rows.reduce((n, r) => n + r.clicks, 0);
  const position = impressions ? rows.reduce((n, r) => n + r.position * r.impressions, 0) / impressions : null;
  return { impressions, clicks, position: position === null ? null : Math.round(position * 10) / 10 };
}

/** Rows sorted by impressions, as fixed-width text lines. */
export function formatRows(rows, dimension, limit) {
  const sorted = [...rows].sort((a, b) => b.impressions - a.impressions).slice(0, limit);
  const lines = [`${'impr'.padStart(6)} ${'clicks'.padStart(6)} ${'ctr'.padStart(6)} ${'pos'.padStart(6)}  ${dimension}`];
  for (const r of sorted) {
    const ctr = `${(r.ctr * 100).toFixed(1)}%`;
    lines.push(`${String(r.impressions).padStart(6)} ${String(r.clicks).padStart(6)} ${ctr.padStart(6)} ${r.position.toFixed(1).padStart(6)}  ${r.keys[0]}`);
  }
  return lines;
}

/** The pages the live sitemap lists: what `lectura` inspects. */
export function sitemapUrls(xml) {
  return [...xml.matchAll(/<loc>\s*([^<\s]+)\s*<\/loc>/g)].map((m) => m[1]);
}

function accessToken(account) {
  const args = ['auth', 'print-access-token', `--impersonate-service-account=${SERVICE_ACCOUNT}`, `--scopes=${SCOPE}`];
  if (account) args.push(`--account=${account}`);
  try {
    return execFileSync('gcloud', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  } catch (err) {
    const detail = String(err.stderr || err.message).split('\n').find((l) => l.startsWith('ERROR')) || err.message;
    throw new Error(
      `Could not impersonate ${SERVICE_ACCOUNT}${account ? ` as ${account}` : ''}.\n${detail}\n` +
        'That identity needs roles/iam.serviceAccountTokenCreator on the service account: see the search-console skill.',
    );
  }
}

async function call(token, path, body) {
  const res = await fetch(`${API}${path}`, {
    method: body ? 'POST' : 'GET',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  const json = await res.json();
  if (!res.ok) throw new Error(`${res.status} ${path}: ${json.error?.message ?? JSON.stringify(json)}`);
  return json;
}

const sitePath = `/webmasters/v3/sites/${encodeURIComponent(SITE)}`;
const analytics = (token, opts) => call(token, `${sitePath}/searchAnalytics/query`, analyticsBody(opts)).then((r) => r.rows ?? []);
const inspect = (token, url) => call(token, '/v1/urlInspection/index:inspect', { inspectionUrl: url, siteUrl: SITE, languageCode: 'es' });

/**
 * One dated reading of everything the SEO agent measures, so every figure it quotes has one source and one
 * date: brand and non-brand searches, landing pages, the sitemap, and the index state of each page it lists.
 * A part that fails is kept as its error, never left out: the agent says what it could not read.
 */
async function reading(token, days, now = new Date()) {
  const range = analyticsBody({ dimension: 'query', days, now });
  const part = async (fn) => {
    try {
      return await fn();
    } catch (err) {
      return { error: err.message };
    }
  };
  const brand = await part(() => analytics(token, { dimension: 'query', days, brand: true, now }));
  const nonbrand = await part(() => analytics(token, { dimension: 'query', days, nonbrand: true, now }));
  const pages = await part(() => analytics(token, { dimension: 'page', days, now }));
  const sitemaps = await part(() => call(token, `${sitePath}/sitemaps`));
  const urls = await part(async () => {
    const res = await fetch(`${ORIGIN}/sitemap.xml`);
    if (!res.ok) throw new Error(`${res.status} ${ORIGIN}/sitemap.xml`);
    return sitemapUrls(await res.text());
  });
  const index = Array.isArray(urls)
    ? await Promise.all(
        urls.map(async (url) => {
          const r = await part(() => inspect(token, url));
          if (r.error) return { url, error: r.error };
          const s = r.inspectionResult?.indexStatusResult ?? {};
          return { url, verdict: s.verdict ?? null, coverage: s.coverageState ?? null, lastCrawl: s.lastCrawlTime ?? null, googleCanonical: s.googleCanonical ?? null };
        }),
      )
    : urls;
  const sum = (rows) => (Array.isArray(rows) ? totals(rows) : rows);
  return {
    site: SITE,
    read: now.toISOString(),
    range: { from: range.startDate, to: range.endDate, days },
    brand: { totals: sum(brand), rows: brand },
    nonbrand: { totals: sum(nonbrand), rows: nonbrand },
    pages,
    sitemaps,
    index,
  };
}

const KNOWN = ['--days', '--nonbrand', '--brand', '--page', '--query', '--limit', '--account', '--json'];

function flag(argv, name) {
  const i = argv.indexOf(name);
  if (i !== -1) return argv[i + 1] ?? null;
  const eq = argv.find((a) => a.startsWith(`${name}=`));
  return eq ? eq.slice(name.length + 1) : null;
}

async function main(argv = process.argv.slice(2)) {
  for (const a of argv) {
    if (a.startsWith('--') && !KNOWN.includes(a.split('=')[0])) {
      console.error(`Unknown flag: ${a.split('=')[0]}\nKnown flags: ${KNOWN.join(', ')}`);
      process.exit(2);
    }
  }
  const valued = new Set(['--days', '--page', '--query', '--limit', '--account']);
  const positional = argv.filter((a, i) => !a.startsWith('--') && !(i > 0 && valued.has(argv[i - 1])));
  const [command, target] = positional;
  const json = argv.includes('--json');
  const account = flag(argv, '--account') || process.env.GSC_ACCOUNT || null;
  const days = Number(flag(argv, '--days') || 28);
  const limit = Number(flag(argv, '--limit') || 50);

  if (!['queries', 'pages', 'sitemaps', 'inspect', 'sites', 'lectura'].includes(command)) {
    console.error('Usage: node scripts/search-console.mjs <queries|pages|sitemaps|inspect <url>|sites|lectura> [flags]');
    process.exit(2);
  }
  if (command === 'inspect' && !target) {
    console.error(`inspect needs a URL, e.g. ${ORIGIN}/`);
    process.exit(2);
  }

  const token = accessToken(account);
  let result;
  if (command === 'sites') result = await call(token, '/webmasters/v3/sites');
  else if (command === 'sitemaps') result = await call(token, `${sitePath}/sitemaps`);
  else if (command === 'inspect') result = await inspect(token, target);
  else if (command === 'lectura') result = await reading(token, days);
  else {
    const dimension = command === 'queries' ? 'query' : 'page';
    const opts = { dimension, days, nonbrand: argv.includes('--nonbrand'), brand: argv.includes('--brand'), page: flag(argv, '--page'), query: flag(argv, '--query') };
    const body = analyticsBody(opts);
    result = await call(token, `${sitePath}/searchAnalytics/query`, body);
    if (!json) {
      const rows = result.rows ?? [];
      const t = totals(rows);
      console.log(`${body.startDate} → ${body.endDate} · ${rows.length} rows · ${t.impressions} impressions · ${t.clicks} clicks`);
      console.log(formatRows(rows, dimension, limit).join('\n'));
      return;
    }
  }
  console.log(JSON.stringify(result, null, 2));
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  main().catch((err) => {
    console.error(err.message);
    process.exit(1);
  });
}
