# Store & CRO Agent v2 — Audit & Build Plan

**From reporting your store to building it.** Today the Store agent tells you returns and
AOV. Next: it audits your Shopify site, tells you what's costing conversions, and — with one
approval — actually fixes it. A build co-pilot, not a report.

> Companion to `AGENT_ARCHITECTURE.md`. Fits the existing model: this is the **`commerce`
> MCP server gaining write tools** + the Store & CRO employee gaining audit + proposals.
> Interactive version: <https://claude.ai/code/artifact/da55ab03-da48-4adc-a3f4-b7d62801f276>

---

## 01 · The Shopify audit — score, then fix

Read-only, **ships first (no new permissions).** Each finding carries an impact estimate and a
one-tap "Fix with agent" that becomes a proposal.

| Dimension | What it checks | Example finding |
|---|---|---|
| **Conversion (CRO)** | PDP completeness, images, reviews, trust badges, add-to-cart friction, mobile | "7 PDPs under 40 words & no reviews — likely killing conversion." |
| **SEO** | Title/meta tags, image alt text, structured data, sitemap, broken links | "31 product images missing alt text; 4 broken links (404)." |
| **Catalog / merchandising** | OOS-but-listed, missing images, thin copy, no bestsellers collection | "OOS hero SKU still advertised; no 'Bestsellers' collection." |
| **Content / pages** | Returns, privacy, shipping, T&C, About, FAQ present & complete | "No shipping-policy page — a top India cart-abandonment trigger." |
| **Trust & India-readiness** | COD, Razorpay/Cashfree, GST invoice, WhatsApp, pincode check, reviews | "COD on but no pincode serviceability check at PDP." |
| **Performance** | Theme/app weight, image size, Core Web Vitals signals | "Homepage LCP 4.2s — hero image is 2.1 MB." |

---

## 02 · The agentic tools — the "do" layer

Each is a real Shopify Admin API write, **approval-gated · draft-first · reversible.** Grouped by risk tier.

| Tool | What it does | Shopify API · scope | Risk | Tier |
|---|---|---|---|---|
| **Write PDP copy + SEO** | Rewrite description, title tag, meta — segment-aware; single or batch | `products` · write_products | low | 1 |
| **Alt-text sweep** | Descriptive alt text on every product image (SEO + a11y) | `product images` · write_products | low | 1 |
| **Draft policy pages** | Returns, refund, shipping, privacy, T&C — India-appropriate, as pages | `pages` · write_content | low | 1 |
| **Build collections** | Bestsellers, New, By-concern — smart or manual, auto-populated | `collections` · write_products | low | 1 |
| **Handle OOS** | Set OOS-but-advertised products to draft / hide, or pause their ads | `product.status` · write_products | med | 1 |
| **Fix broken links** | Create 301 redirects for 404s & changed URLs | `url_redirects` · write_content | low | 1 |
| **SEO blog drafts** | Category / how-to posts for organic discovery | `blogs/articles` · write_content | low | 2 |
| **Theme section tweaks** | Trust badges, reorder sections, hero copy, announcement bar | `theme assets` · write_themes | high | 2 |
| **Inject widgets** | Reviews / WhatsApp / pincode-check via theme app extension | `script_tags / extensions` | high | 3 |

**What the API can't do (be honest):** true image compression at source, deep checkout
customization (Plus-only), real page-speed rewrites → these become *guided* steps, not one-click.

---

## 03 · The interaction — make life easy

Plain-English intent in, safe change out. The founder never touches the theme editor unless they want to.

```
🗣️ "Rewrite my 10 best-sellers, lead with the derm claim"
   → ✍️ agent drafts → 👀 before/after preview → 🔐 approve (all / per-item)
   → ✅ applied → ↩︎ one-tap undo
```

- **Batch by default** — "fix SEO on all 40 products" is one approval, not forty.
- **Audit → fix loop** — every audit finding has a "Fix with agent" that pre-loads the right tool.
- **Preview everything** — a diff/mock before anything touches the live store.
- **Reversible** — every write snapshots the previous value; undo restores it.

---

## 04 · Governance — writing to a live store is high-stakes

- **Approval-gated** — reuses the existing task engine + `write_exec` (draft → `waiting_approval` → apply).
- **Draft-first** — create as draft/unpublished where the API allows; publish only on approval.
- **Reversible** — store prior state per change; per-change and batch undo.
- **Scoped & audited** — request only `write_products / write_content / write_themes` as needed; every write logged to `audit_log`.
- **Blast-radius caps** — a batch over N items re-confirms; no bulk destructive ops without explicit intent.

---

## 05 · Build ladder

1. **Audit v1 — read-only, ship now.** No new scopes. Store agent runs the scored audit; findings become tasks with fix-proposals (dormant until writes land). Immediate value + a strong demo.
2. **Generate-only (interim, no scopes).** Agent writes the PDP copy, policies, SEO, collection plan — you copy-paste. Value before app review.
3. **Tier-1 write tools.** PDP copy, alt text, policy pages, collections, OOS, redirects — approval-gated + draft-first + undo. Needs `write_products` / `write_content`.
4. **Tier-2/3 theme & widgets.** Section tweaks, trust / WhatsApp / pincode widgets — highest risk, most guardrails. `write_themes`.

### The dependency to name
Steps 3–4 need **Shopify write scopes** (`write_products/content/themes`) — a scope upgrade that
runs through **app review** (the pending P0 punch list). Until that clears, **Step 1 (audit) and
Step 2 (generate-and-paste) deliver real value with today's read-only access** — so we don't block
on review.
