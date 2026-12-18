import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
