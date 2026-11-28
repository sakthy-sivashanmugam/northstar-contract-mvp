---
version: 1
slug: "frontend-src-pages-workspacepage-tsx"
primary_target: "frontend/src/pages/WorkspacePage.tsx"
related_targets: ["frontend/src/pages/SignInPage.tsx","frontend/src/components/ContractPanel.tsx"]
---

# Contracts workspace

## Scope and mode

Operate. Sign-in screen, contracts workspace (filters, bucket tabs, table, pager) and the contract detail side panel, routes `/sign-in`, `/contracts`, `/contracts/:id`.

## Audience, job, constraints

Procurement Users and Business Owners triaging supplier-contract expiries at office desks a few times a week. Job: see what expires soonest, who owns it, what needs attention, open one contract. Data comes only from `/api/v1` (Stage 3 + lookups); token in memory only; no create/edit/approve; never implies real email.

## Unresolved decisions

None open. Tab counts are whole-portfolio; alert state stays out of the table; sort is end date ascending.

## Direction contract

THESIS: Expiry buckets are file-divider tabs over one drawer of contracts, so the portfolio reads like a well-kept filing cabinet. Refuses the KPI-card dashboard over a generic grey table.

OWN-WORLD: Graphite #2b3138 top bar on an off-white #fbfbfa ground; Public Sans with tabular figures. Bucket colours are index-tab colours: red 0–30, orange 31–60, ochre 61–90, green Active, slate Expired, each a tab swatch, a 6px row edge and a tinted text pill. Square-cornered tabs sit on the drawer's top border; hairline rules; no cards, no shadows on the table.

STORY: The visitor sees the whole portfolio soonest-first, understands which bucket each contract is in at a glance, narrows by tab, search or filter, and opens a contract to read its dates, owners, notice warning and alert history.

FIRST VIEWPORT: Graphite bar (product name, Sample data label, user, Sign out). Page heading, then one filter row (search, Category, Owner, end-date range, result count). The tab row All, 0–30, 31–60, 61–90, Active, Expired with portfolio counts, attached to the table's top edge. Table fills the rest; the primary action is selecting a row, which opens a 400px side panel.

FORM: Tabbed Filing Drawer, position 1 of the grounded list, locked by the user's steer in the safer re-roll; seed:1dac1fcc3521b56f.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
