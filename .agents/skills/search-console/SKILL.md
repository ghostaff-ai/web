---
name: search-console
description: Read Google Search Console for ghostaff.ai from the CLI (what people search to find us, brand vs non-brand, which pages rank, whether a page is indexed, the sitemap's state) through `scripts/search-console.mjs`, and how its keyless service-account access is set up. Use when asked how the site is doing in Google, whether a page is indexed, what searches bring visitors, to measure an SEO change, or to add someone to the access. It is the site's only source of visitor data: there is no analytics (EU rule, AGENTS.md).
---

# Search Console: ghostaff.ai in Google

## Ask it

```bash
node scripts/search-console.mjs lectura                          # one JSON with everything (the SEO agent's dated reading)
node scripts/search-console.mjs queries --brand --days=28        # «ghostaff» and its typos
node scripts/search-console.mjs queries --nonbrand --days=28     # generic searches: what content work moves
node scripts/search-console.mjs pages --days=28                  # landing pages
node scripts/search-console.mjs queries --page=https://ghostaff.ai/
node scripts/search-console.mjs inspect https://ghostaff.ai/en/  # indexed? last crawl? Google's canonical?
node scripts/search-console.mjs sitemaps
node scripts/search-console.mjs sites                            # which properties the service account sees
```

`--json` prints the raw API response. Tables sort by impressions and show clicks, CTR and average
position. The range is the last N days ending two days back, where the data stops.

## Read it right

- **A new site has no data for weeks.** Empty tables in the first weeks mean Google has not shown the
  site yet, not that the script fails. `inspect` says whether a page is in the index.
- **Brand first.** «ghostaff» is a made-up word: once the home is indexed it should rank first for it.
  `BRAND_REGEX` in the script lists the spellings; extend it when a typo shows up as a generic row. Not
  «ghost» alone, which is a generic word.
- **Impressions come before clicks.** Position 6–10 is the bottom of page one: impressions, few clicks.
- **A sitemap at «Couldn't fetch» with an empty «Last read» is queued, not failing** (`isPending: true`).
  Don't remove and resubmit it; Googlebot also finds it through `robots.txt`.
- **«Crawled, currently not indexed»** on a page a few days old is normal; worry after a few weeks.
- **There is no API to request indexing** for ordinary pages. «Request indexing» in URL Inspection is a
  manual click by a person signed in to the property (about 10 a day).

## How the access works

- **Property:** `https://ghostaff.ai/` (URL prefix), verified by the `google-site-verification` meta tag
  that `src/layouts/Base.astro` puts on the home pages: never remove it, or the property loses its
  verification. `www.ghostaff.ai` redirects to it, so a domain property adds nothing the script needs.
  Owner: `ghostaff.ai@gmail.com`.
- **Service account:** `search-console-reader@ghostaff-prod.iam.gserviceaccount.com`, a user on the
  property, **no key**. The script asks gcloud for a token as it
  (`gcloud auth print-access-token --impersonate-service-account=…`) with the `webmasters.readonly` scope
  only, so it cannot write whatever the property permission says.
- **Who can impersonate:** an identity holding `roles/iam.serviceAccountTokenCreator` on that service
  account: space «Ghostaff»'s Google Cloud account in Ghostaff
  (`org-f570bbd4326a40a48b50ae79@ghostaff-tenants-beta.iam.gserviceaccount.com`, what its SEO agent's
  runs use) and `ghostaff.ai@gmail.com`. Pick one with `--account=` or `GSC_ACCOUNT`; without either,
  gcloud's active credentials.
- **Add someone** (an owner of `ghostaff-prod` runs it, then wait about a minute for IAM):

  ```bash
  gcloud iam service-accounts add-iam-policy-binding \
    search-console-reader@ghostaff-prod.iam.gserviceaccount.com --project=ghostaff-prod \
    --member=user:<email> --role=roles/iam.serviceAccountTokenCreator --condition=None
  ```

- **Errors:** `Could not impersonate` → the identity lacks the grant, or got it under a minute ago.
  `sites` returning `{}` → the service account is not a user on the property (Search Console →
  Settings → Users and permissions). `403 … API has not been used` → `searchconsole.googleapis.com` is
  off in `ghostaff-prod`.
