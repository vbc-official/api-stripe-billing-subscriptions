#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="046"
SKILL_SLUG="api-stripe-billing-subscriptions"
REPO_URL="https://github.com/vbc-official/api-stripe-billing-subscriptions.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Pricing Model" "Plans, currencies, seat-based vs flat vs metered usage, and trial rules."
  printf '  - %s: %s\n' "Entitlement Rules" "Access policy during past_due grace periods, cancellations (cancel_at_period_end), and downgrades."
  printf '  - %s: %s\n' "Stripe Configuration" "Product/Price IDs, webhook signing secret, and Customer Portal settings."
  printf '  - %s: %s\n' "Idempotency & Storage" "Local subscriptions, customers, and processed_stripe_events tables."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Billing & processed_webhook_events database schema."
  printf '%s\n' "2. [ ] Raw-body Stripe webhook endpoint with signature verification and deduplication."
  printf '%s\n' "3. [ ] Explicit entitlement resolver mapping Stripe statuses to feature access."
  printf '%s\n' "4. [ ] Stripe CLI (stripe trigger) integration tests covering checkout, upgrade, and payment failure."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
