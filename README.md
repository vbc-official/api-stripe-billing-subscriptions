# Subscription Billing State Machines, Proration, and Webhook Sync (Quản lý Trạng thái Subscription Billing, Proration và Đồng bộ Webhook)

> **Category / Danh mục:** Backend & API Architecture | **Repository:** `vbc-official/api-stripe-billing-subscriptions` | **License:** MIT

- **EN:** Implements reliable SaaS subscription billing with Stripe, featuring idempotent checkout/portal flows, webhook-driven entitlement state machines, proration handling, and reconciliation.
- **VI:** **Quản lý Trạng thái Subscription Billing, Proration và Đồng bộ Webhook** - Triển khai hệ thống thu phí định kỳ SaaS tin cậy với Stripe gồm luồng checkout/portal idempotent, máy trạng thái quyền lợi theo webhook, xử lý proration và đối soát.

---

## 1. Overview & Core Capabilities / Tổng quan & Chức năng

This bilingual SEO skill equips AI agents and practitioners with a complete, repeatable execution workflow for **Subscription Billing State Machines, Proration, and Webhook Sync** (**Quản lý Trạng thái Subscription Billing, Proration và Đồng bộ Webhook**):
1. **Input Schema Enforcement / Kiểm tra đầu vào:** Validates 4 required input fields before execution begins.
2. **Structured 5-Step Workflow / Quy trình 5 bước chuẩn:** Guides execution from discovery and standards checks through final deliverable generation.
3. **Guardrails & Quality Gate / Kiểm soát chất lượng:** Enforces domain rules, highlights common failure modes, and provides a 4-item verification checklist.

## 2. When to Use & Sample Prompts / Khi nào sử dụng & Câu lệnh mẫu

- Building SaaS subscription plans (monthly/annual, tiered seats, usage-based) with Stripe Checkout and Customer Portal.
- Eliminating race conditions where users pay in Checkout but entitlements are not yet provisioned on redirect.
- Handling upgrades, downgrades, failed renewals, dunning, and cancellations cleanly.

**Sample Prompts (EN / VI):**
- *"Use `api-stripe-billing-subscriptions` to execute Subscription Billing State Machines, Proration, and Webhook Sync for my current project."*
- *"Áp dụng skill `api-stripe-billing-subscriptions` (Quản lý Trạng thái Subscription Billing, Proration và Đồng bộ Webhook) cho dự án hiện tại và xuất checklist nghiệm thu."*
- *"Generate the required input template and verification checklist for Subscription Billing State Machines, Proration, and Webhook Sync."*

## 3. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn

- Webhooks are the source of truth for billing state: never grant permanent entitlements solely from a client-side success redirect.
- Idempotent, out-of-order-safe webhook processing: verify Stripe-Signature, store processed event.id values, and fetch/compare latest subscription state.
- Explicit entitlement state machine: map Stripe statuses (trialing, active, past_due, unpaid, canceled) to clear product access rules.

## 4. Required Inputs / Dữ liệu đầu vào

| Input Field | Requirement & Format |
| :--- | :--- |
| **Pricing Model** | Plans, currencies, seat-based vs flat vs metered usage, and trial rules. |
| **Entitlement Rules** | Access policy during past_due grace periods, cancellations (cancel_at_period_end), and downgrades. |
| **Stripe Configuration** | Product/Price IDs, webhook signing secret, and Customer Portal settings. |
| **Idempotency & Storage** | Local subscriptions, customers, and processed_stripe_events tables. |

**Sample JSON Payload (`input.json`):**
```json
{
  "Pricing Model": "<Plans, currencies, seat-based vs flat vs metered>",
  "Entitlement Rules": "<Access policy during past_due grace periods, can>",
  "Stripe Configuration": "<Product/Price IDs, webhook signing secret, and C>",
  "Idempotency & Storage": "<Local subscriptions, customers, and processed_st>"
}
```

## 5. Step-by-Step Workflow / Quy trình thực hiện từng bước

### Step 1: Model Local Billing & Entitlement Tables
  - Store stripe_customer_id, stripe_subscription_id, price_id, status, current_period_end, and cancel_at_period_end on the tenant billing record.
  - Create a processed_webhook_events table keyed by Stripe event_id for deduplication.

### Step 2: Implement Checkout and Portal Endpoints
  - Create Stripe Customers lazily (with idempotency keys) and pass client_reference_id / metadata.tenant_id into Checkout Sessions.
  - Provide a Customer Portal session endpoint for self-serve payment method updates, invoices, and cancellations.

### Step 3: Build Verified, Idempotent Webhook Handler
  - Verify stripe.webhooks.constructEvent(rawBody, sig, webhookSecret) using the raw unparsed request bytes.
  - Handle checkout.session.completed, customer.subscription.created/updated/deleted, and invoice.payment_failed/paid idempotently, returning 200 quickly.

### Step 4: Handle Upgrades, Proration, and Grace Periods
  - Configure proration_behavior (create_prorations or always_invoice) explicitly when modifying subscription items via API.
  - Allow configurable grace-period access during past_due while surfacing a billing banner, and revoke paid features on unpaid/canceled.

### Step 5: Add Sync-on-Return & Nightly Reconciliation
  - When a user returns to /billing/success?session_id=..., optionally fetch the Checkout Session from Stripe to eliminate webhook race lag in the UI.
  - Run a periodic reconciliation job for active/past_due subscriptions to catch any missed webhook events.

## 6. Rules, Formulas & Guardrails / Quy tắc & Định mức kiểm soát

- Always verify Stripe-Signature against the raw request body buffer before JSON parsing.
- Never trust price amounts or plan IDs sent from the client browser; look up canonical Stripe Price IDs on the server.
- Always pass Stripe Idempotency-Key on customer creation, subscription updates, and refunds.

## 7. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu

### Common Pitfalls to Avoid
- [!] Parsing JSON body middleware before Stripe webhook signature verification, causing constructEvent to fail.
- [!] Granting Pro features only on the /success redirect URL, leaving users unprovisioned if they close the tab before redirect.
- [!] Overwriting a newer subscription state when Stripe delivers webhook events out of order.

### Verification Checklist
- [ ] Billing & processed_webhook_events database schema.
- [ ] Raw-body Stripe webhook endpoint with signature verification and deduplication.
- [ ] Explicit entitlement resolver mapping Stripe statuses to feature access.
- [ ] Stripe CLI (stripe trigger) integration tests covering checkout, upgrade, and payment failure.

## 8. Installation & Repository Layout / Hướng dẫn Cài đặt & Cấu trúc Kho

### Quick Install / Cài đặt nhanh
```bash
git clone https://github.com/vbc-official/api-stripe-billing-subscriptions.git
```

- **Antigravity Plugin:** Copy this repository into `%USERPROFILE%\.gemini\config\plugins\api-stripe-billing-subscriptions` (Windows) or `~/.gemini/config/plugins/api-stripe-billing-subscriptions` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** Copy `skills/api-stripe-billing-subscriptions/` into `.agents/skills/api-stripe-billing-subscriptions` or `.claude/skills/api-stripe-billing-subscriptions`.

### Repository Layout / Cấu trúc tệp
```text
api-stripe-billing-subscriptions/
├── SKILL.md                              # Bilingual EN/VI agent instruction specification
├── skills/api-stripe-billing-subscriptions/SKILL.md         # Plugin-compatible skill path
├── plugin.json                           # Antigravity plugin manifest
├── README.md                             # Bilingual EN/VI user & SEO guide
└── assets/icon.svg
```

## License / Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
