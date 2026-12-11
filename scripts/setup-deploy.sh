#!/usr/bin/env bash
# One-time setup of what lets GitHub publish ghostaff.ai (.github/workflows/deploy.yml): in Google
# Cloud project ghostaff-prod, a service account that can deploy Firebase Hosting and nothing else,
# and a Workload Identity provider that hands it only to that workflow, on develop, run from this
# repo or from ghostaff-ai/app (whose web.yml calls it). Safe to re-run: every step checks first.
#
#   bash scripts/setup-deploy.sh
#
# Needs gcloud signed in as ghostaff.ai@gmail.com, owner of ghostaff-prod (the gcloud configuration
# `ghostaff-prod` on the founders' Macs). Creates no key: GitHub signs in with its own OIDC token.
#
# A pool of its own, `github-web`, not the app's `github`: a binding on a pool's principalSet holds
# for every provider in that pool, and the app's production deployer is bound to «ghostaff-ai/app»
# in `github`. A provider there that admitted develop would let develop reach that deployer.
set -euo pipefail
export CLOUDSDK_ACTIVE_CONFIG_NAME=${CLOUDSDK_ACTIVE_CONFIG_NAME:-ghostaff-prod}

P=ghostaff-prod
PROJECT_NUMBER=664656500315
POOL=github-web
PROVIDER=ghostaff-web
SA_NAME=web-deployer
SA="$SA_NAME@$P.iam.gserviceaccount.com"
WORKFLOW='ghostaff-ai/web/.github/workflows/deploy.yml@refs/heads/develop'

echo "== Service account $SA"
gcloud iam service-accounts describe "$SA" --project "$P" >/dev/null 2>&1 ||
  gcloud iam service-accounts create "$SA_NAME" --project "$P" --display-name "ghostaff.ai deployer (GitHub)"
# Firebase Hosting and the API check the Firebase CLI makes before a deploy; no other role.
for role in roles/firebasehosting.admin roles/serviceusage.serviceUsageConsumer; do
  gcloud projects add-iam-policy-binding "$P" --member "serviceAccount:$SA" --role "$role" \
    --condition None >/dev/null
done

echo "== Workload Identity: $WORKFLOW only, from ghostaff-ai/web or ghostaff-ai/app on develop"
gcloud iam workload-identity-pools describe "$POOL" --location global --project "$P" >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools create "$POOL" --location global --project "$P" \
    --display-name "GitHub: ghostaff.ai deploy"
CONDITION="(assertion.repository == 'ghostaff-ai/web' || assertion.repository == 'ghostaff-ai/app')"
CONDITION+=" && assertion.ref == 'refs/heads/develop' && assertion.job_workflow_ref == '$WORKFLOW'"
if gcloud iam workload-identity-pools providers describe "$PROVIDER" --location global \
  --workload-identity-pool "$POOL" --project "$P" >/dev/null 2>&1; then VERB=update-oidc; else VERB=create-oidc; fi
gcloud iam workload-identity-pools providers "$VERB" "$PROVIDER" --location global --workload-identity-pool "$POOL" \
  --project "$P" --issuer-uri https://token.actions.githubusercontent.com \
  --attribute-mapping "google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref,attribute.job_workflow_ref=assertion.job_workflow_ref" \
  --attribute-condition "$CONDITION" >/dev/null
# Every identity of this pool passed the condition above.
gcloud iam service-accounts add-iam-policy-binding "$SA" --project "$P" --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/$POOL/*" \
  >/dev/null

echo "== Done: provider projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/$POOL/providers/$PROVIDER, account $SA"
