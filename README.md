# ghostaff.ai

The public website of Ghostaff. See [AGENTS.md](AGENTS.md).

## Setup

```bash
git clone git@github.com:ghostaff-ai/web.git ~/githubs/ghostaff-ai/web
cd ~/githubs/ghostaff-ai/web && pnpm install && pnpm dev
```

To make the film (docs/film.md), Claude Code needs Higgsfield's MCP server, signed in with the
Ghostaff Higgsfield account:

```bash
claude mcp add --transport http --scope user higgsfield https://mcp.higgsfield.ai/mcp
```

## Checks

`pnpm check` (types) and `pnpm build` run on every pull request (`.github/workflows/ci.yml`).

## Deploy (Firebase Hosting, `ghostaff-prod`)

ghostaff.ai serves two things from one Hosting site: this site at `/` and the app at `/app`, the web
build of [ghostaff-ai/app](https://github.com/ghostaff-ai/app) (its `docs/plans/ongoing/desktop-web.md`,
step 3). A deploy replaces the whole site, so both are always built and deployed together, from here.
`/app/**` falls back to the app's `index.html` (`firebase.json`); someone already signed in who opens
`/` or `/en/` goes straight to `/app`. The app talks to beta until production is up.

**Every green `develop` goes live by itself** (Jaime, 2026-12-11): `.github/workflows/deploy.yml` runs when
CI passes on this repo's `develop` or on ghostaff-ai/app's (its `web.yml` calls it), builds each at the
newest commit of its `develop` that passed CI, and deploys. Google signs it in as
`web-deployer@ghostaff-prod`, which can deploy Hosting and nothing else, only for that workflow on
`develop`; `scripts/setup-deploy.sh` set that up (re-run it as owner of `ghostaff-prod` if it ever
changes). The app's build reads the public beta key from the repository variable
`SUPABASE_ANON_KEY_BETA`, set in both repos. To publish again without a new commit: Actions, «Deploy»,
«Run workflow» on `develop`.

By hand, from a laptop: the Firebase CLI signed in as ghostaff.ai@gmail.com (`firebase login:add`,
then `--account ghostaff.ai@gmail.com` or `firebase login:use`), and the app's checkout beside this one
(`../app`, or `APP_DIR`), on `develop` and pulled, with its `apps/mobile/.env`.

```bash
pnpm build:all && firebase hosting:channel:deploy preview --expires 30d   # a preview URL
pnpm build:all && firebase deploy --only hosting                          # live
```

`pnpm build` alone builds only this site, without `/app`; `firebase.json`'s predeploy refuses to deploy that. To look at both locally,
`pnpm build:all && firebase emulators:start --only hosting --project demo-ghostaff` (port 5055).

## Legal pages

`/privacidad` and `/terminos` (`src/legal/es/*.md`) show under `pnpm dev` with a «Borrador» banner and
are left out of `pnpm build` until `LEGAL_PUBLISHED` in `src/legal/index.ts` is `true`.
