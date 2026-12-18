#!/usr/bin/env python3
"""Python runner and input validator for api-stripe-billing-subscriptions."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "046",
  "slug": "api-stripe-billing-subscriptions",
  "title": "Subscription Billing State Machines, Proration, and Webhook Sync",
  "description": "Implements reliable SaaS subscription billing with Stripe, featuring idempotent checkout/portal flows, webhook-driven entitlement state machines, proration handling, and reconciliation.",
  "category": "Backend & API Architecture",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Pricing Model",
      "detail": "Plans, currencies, seat-based vs flat vs metered usage, and trial rules."
    },
    {
      "field": "Entitlement Rules",
      "detail": "Access policy during past_due grace periods, cancellations (cancel_at_period_end), and downgrades."
    },
    {
      "field": "Stripe Configuration",
      "detail": "Product/Price IDs, webhook signing secret, and Customer Portal settings."
    },
    {
      "field": "Idempotency & Storage",
      "detail": "Local subscriptions, customers, and processed_stripe_events tables."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Model Local Billing & Entitlement Tables",
      "actions": [
        "Store stripe_customer_id, stripe_subscription_id, price_id, status, current_period_end, and cancel_at_period_end on the tenant billing record.",
        "Create a processed_webhook_events table keyed by Stripe event_id for deduplication."
      ]
    },
    {
      "stepTitle": "Implement Checkout and Portal Endpoints",
      "actions": [
        "Create Stripe Customers lazily (with idempotency keys) and pass client_reference_id / metadata.tenant_id into Checkout Sessions.",
        "Provide a Customer Portal session endpoint for self-serve payment method updates, invoices, and cancellations."
      ]
    },
    {
      "stepTitle": "Build Verified, Idempotent Webhook Handler",
      "actions": [
        "Verify stripe.webhooks.constructEvent(rawBody, sig, webhookSecret) using the raw unparsed request bytes.",
        "Handle checkout.session.completed, customer.subscription.created/updated/deleted, and invoice.payment_failed/paid idempotently, returning 200 quickly."
      ]
    },
    {
      "stepTitle": "Handle Upgrades, Proration, and Grace Periods",
      "actions": [
        "Configure proration_behavior (create_prorations or always_invoice) explicitly when modifying subscription items via API.",
        "Allow configurable grace-period access during past_due while surfacing a billing banner, and revoke paid features on unpaid/canceled."
      ]
    },
    {
      "stepTitle": "Add Sync-on-Return & Nightly Reconciliation",
      "actions": [
        "When a user returns to /billing/success?session_id=..., optionally fetch the Checkout Session from Stripe to eliminate webhook race lag in the UI.",
        "Run a periodic reconciliation job for active/past_due subscriptions to catch any missed webhook events."
      ]
    }
  ],
  "rules": [
    "Always verify Stripe-Signature against the raw request body buffer before JSON parsing.",
    "Never trust price amounts or plan IDs sent from the client browser; look up canonical Stripe Price IDs on the server.",
    "Always pass Stripe Idempotency-Key on customer creation, subscription updates, and refunds."
  ],
  "pitfalls": [
    "Parsing JSON body middleware before Stripe webhook signature verification, causing constructEvent to fail.",
    "Granting Pro features only on the /success redirect URL, leaving users unprovisioned if they close the tab before redirect.",
    "Overwriting a newer subscription state when Stripe delivers webhook events out of order."
  ],
  "checklist": [
    "Billing & processed_webhook_events database schema.",
    "Raw-body Stripe webhook endpoint with signature verification and deduplication.",
    "Explicit entitlement resolver mapping Stripe statuses to feature access.",
    "Stripe CLI (stripe trigger) integration tests covering checkout, upgrade, and payment failure."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
