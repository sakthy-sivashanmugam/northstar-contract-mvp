# DESIGN.md — UX direction

> UX intent for the internal Procurement workspace. This file is about *what the user experiences*, not how the frontend is built. Scope is bounded by [PRODUCT.md](PRODUCT.md).

## 1. Design principles

- **Internal enterprise tool, not a marketing site.** Use a calm, neutral palette, dense but readable data, and no decorative imagery.
- **Expiry risk first.** The first thing a user sees answers "what needs attention soon?"
- **Read-only clarity.** The MVP has no create, edit or upload actions, so the UI should not suggest that it does.
- **Consistent status language.** The same status names, bucket labels and colours appear on every screen.
- **Nothing ambiguous about dates.** Show dates in full (e.g. `14 Mar 2027`) and show "days remaining" next to them.

## 2. Main workspace (contracts dashboard)

A single workspace page combining overview and list:

1. **Header**: the product name and an indication that sample data is in use.
2. **Expiry summary strip**: counts for **Expiring 0–30**, **31–60**, **61–90**, **Expired** and **Active**. Selecting a count applies the matching filter to the list below. This is the only "dashboard" element, and the MVP has no charts.
3. **Contract list**: see §3.

There are only two views: the workspace and the contract detail view.

## 3. Contract list, search and filter

- **Table layout** with the columns supplier, contract identifier/title, end date, days remaining, status, bucket, Procurement Owner and notice-period flag.
- **Search box** for free-text search, above the table.
- **Filters** for status and expiry bucket, shown as simple selectable controls next to the search.
- Active filters are visible and can be cleared individually or all at once.
- The default sort puts the soonest expiry first.
- **Empty state**: "No contracts match your search", plus a clear-filters action.
- **Loading and error states** are explicit. A failed load shows an error and a retry action, never an empty table that looks like "no contracts".
- Selecting a row opens the contract details.

## 4. Contract details

Show the full record of one contract, grouped into sections:

- **Summary**: supplier, contract identifier/title, status badge and days remaining.
- **Dates and terms**: start date, end date, notice period, plus the long-notice-period flag with a short explanation ("Notice period exceeds 90 days. The 90-day reminder will arrive after the notice deadline.").
- **Ownership**: Procurement Owner and Business Owner. A missing Procurement Owner is shown explicitly (e.g. "Not assigned. Alerts go to the shared mailbox.").
- **Alert history**: see §6.
- A clear way back to the list that keeps the user's search and filters.

## 5. Expiry status and buckets

| Status | Meaning | Visual |
|---|---|---|
| Active | > 90 days to expiry | Neutral/green badge |
| Expiring Soon | 0–90 days to expiry, with a 0–30 / 31–60 / 61–90 bucket | Amber badge, with stronger emphasis for 0–30 |
| Expired | End date has passed | Red/grey badge |

- Status is **never shown by colour alone**. Every badge carries a text label, and the bucket is shown as text (e.g. "Expiring Soon · 0–30 days").
- The long-notice-period flag is a separate indicator (icon and text), not a status.

## 6. Alert visibility

- The contract details show **alert history** from the audit trail: date sent, recipient, whether the shared-mailbox fallback was used, and the outcome.
- If no alert has been sent yet, show "No expiry alert sent yet".
- The list may show a small "alert sent" indicator per contract.
- Alerts go to an email sandbox/mock. The UI must not suggest that real email, Outlook or Teams delivery took place.

## 7. Accessibility

- Target **WCAG 2.1 AA**.
- Everything can be done with a keyboard: search, filters, table row selection and navigation back.
- Visible focus indicators.
- Semantic table markup with proper headers. Status badges and flags are readable by screen readers.
- Colour contrast meets AA. Status is never conveyed by colour alone.
- Filter changes and result counts are announced to assistive technology.

## 8. Responsive considerations

- **Desktop-first** (the primary use is office laptops and monitors).
- On narrower screens (tablet / small laptop), the table keeps the key columns (supplier, end date, status) and secondary columns collapse or move into details.
- On phone width the layout must remain usable (stacked rows or cards, no horizontal page scroll). It is not a primary target.

## 9. Not in this design

There are no create, edit, upload or approval screens, no renewal workflow, no document viewer, no AI assistant or chat, and no notification inbox beyond the per-contract alert history. See [PRODUCT.md §5](PRODUCT.md).
