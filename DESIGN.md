---
name: Northstar Contracts
description: Internal supplier-contract expiry workspace, kept like a well-ordered filing drawer.
colors:
  graphite: "#2b3138"
  graphite-raised: "#3a424b"
  on-graphite: "#ffffff"
  on-graphite-muted: "#c9ced4"
  ground: "#fbfbfa"
  surface: "#ffffff"
  surface-sunk: "#eef0f2"
  surface-hover: "#f5f6f7"
  surface-selected: "#edf0f3"
  ink: "#1f252b"
  muted: "#5a616a"
  rule: "#c8ccd1"
  rule-soft: "#e6e8eb"
  red-solid: "#d0342c"
  red-tint: "#fbe4e2"
  red-ink: "#93190f"
  orange-solid: "#e8872a"
  orange-tint: "#fcecdc"
  orange-ink: "#833f07"
  ochre-solid: "#c9a227"
  ochre-tint: "#f6efd2"
  ochre-ink: "#5c4700"
  green-solid: "#2f7d5b"
  green-tint: "#e0f0e7"
  green-ink: "#1b553b"
  slate-solid: "#6b7280"
  slate-tint: "#eceef0"
  slate-ink: "#3b424b"
typography:
  figure:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.625rem"
    fontWeight: 700
    lineHeight: 1.1
  headline:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 700
    lineHeight: 1.25
  body:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "tnum"
  body-sm:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "tnum"
  label:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.45
  section-label:
    fontFamily: "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 700
    letterSpacing: "0.06em"
rounded:
  xs: "2px"
  sm: "3px"
  md: "4px"
  tab: "3px 3px 0 0"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
  "8": "32px"
  "12": "48px"
components:
  topbar:
    backgroundColor: "{colors.graphite}"
    textColor: "{colors.on-graphite}"
    height: "52px"
    padding: "0 24px"
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "34px"
    padding: "0 12px"
  button-hover:
    backgroundColor: "{colors.surface-hover}"
  button-primary:
    backgroundColor: "{colors.graphite}"
    textColor: "{colors.on-graphite}"
    rounded: "{rounded.md}"
    height: "40px"
  button-primary-hover:
    backgroundColor: "{colors.graphite-raised}"
  button-on-dark:
    backgroundColor: "transparent"
    textColor: "{colors.on-graphite}"
    rounded: "{rounded.md}"
    height: "34px"
  button-on-dark-hover:
    backgroundColor: "{colors.graphite-raised}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "36px"
    padding: "0 12px"
  tab:
    backgroundColor: "{colors.surface-sunk}"
    textColor: "{colors.ink}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.tab}"
    padding: "9px 14px 8px"
  tab-selected:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
  pill-red:
    backgroundColor: "{colors.red-tint}"
    textColor: "{colors.red-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 8px"
  pill-orange:
    backgroundColor: "{colors.orange-tint}"
    textColor: "{colors.orange-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 8px"
  pill-ochre:
    backgroundColor: "{colors.ochre-tint}"
    textColor: "{colors.ochre-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 8px"
  pill-green:
    backgroundColor: "{colors.green-tint}"
    textColor: "{colors.green-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 8px"
  pill-slate:
    backgroundColor: "{colors.slate-tint}"
    textColor: "{colors.slate-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 8px"
  row-edge:
    width: "6px"
  table-row-hover:
    backgroundColor: "{colors.surface-hover}"
  table-row-selected:
    backgroundColor: "{colors.surface-selected}"
  side-panel:
    backgroundColor: "{colors.surface}"
    width: "400px"
    padding: "24px 28px 32px"
  callout:
    backgroundColor: "{colors.orange-tint}"
    textColor: "{colors.orange-ink}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
  callout-neutral:
    backgroundColor: "{colors.surface-sunk}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
---

# DESIGN.md — UX direction

> UX intent for the internal Procurement workspace. This file is about *what the user experiences*, not how the frontend is built. Scope is bounded by [PRODUCT.md](PRODUCT.md).
>
> Sections 1–9 are the team-approved UX direction and are kept as written. Where the first build differs, a **Build note** says so beneath the affected passage. The built visual system (tokens, type, layout, components) follows in the sections after §9; the YAML frontmatter above is its normative token layer.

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

> **Build note.** The summary strip is built as **file-divider tabs** attached to the top edge of the contract table, in the order **All, 0–30, 31–60, 61–90, Active, Expired**. Each tab shows a colour swatch and a **whole-portfolio** count (counts do not change with search or filters). Selecting a tab filters the list. The contract detail view opens as a **side panel** beside the list (route `/contracts/:id`), not as a separate page; it overlays the list at 1024px and below and fills the screen on phones. A sign-in screen (`/sign-in`) precedes the workspace.

## 3. Contract list, search and filter

- **Table layout** with the columns supplier, contract identifier/title, end date, days remaining, status, bucket, Procurement Owner and notice-period flag.
- **Search box** for free-text search, above the table.
- **Filters** for status and expiry bucket, shown as simple selectable controls next to the search.
- Active filters are visible and can be cleared individually or all at once.
- The default sort puts the soonest expiry first.
- **Empty state**: "No contracts match your search", plus a clear-filters action.
- **Loading and error states** are explicit. A failed load shows an error and a retry action, never an empty table that looks like "no contracts".
- Selecting a row opens the contract details.

> **Build note.** Built columns, in order: a 6px bucket-colour edge, **Contract** (identifier with title beneath), **Supplier**, **Procurement owner**, **Expiry date**, **Days left**, **Status**, **Expiry notification**. The status pill shows the status only; the bucket is shown separately in the Expiry notification column (bell icon + "Expires in 0–30 days" in the bucket's tone, empty unless Expiring Soon) and by the row edge colour. There is no Attention column: contracts needing attention show an orange warning icon to the left of the contract ID (an empty slot of the same width keeps IDs aligned); hovering, focusing or tapping it shows the messages ("Notice period exceeds 90 days", "No owner · alerts to shared mailbox") in a tooltip. Status and bucket filtering is done by the tabs (§2); the filter row beside the search holds **Category**, **Procurement owner** and an **end-date range**, plus a clear-filters action.

## 4. Contract details

Show the full record of one contract, grouped into sections:

- **Summary**: supplier, contract identifier/title, status badge and days remaining.
- **Dates and terms**: start date, end date, notice period, plus the long-notice-period flag with a short explanation ("Notice period exceeds 90 days. The 90-day reminder will arrive after the notice deadline.").
- **Ownership**: Procurement Owner and Business Owner. A missing Procurement Owner is shown explicitly (e.g. "Not assigned. Alerts go to the shared mailbox.").
- **Alert history**: see §6.
- A clear way back to the list that keeps the user's search and filters.

> **Build note.** The way back is the panel's close button (or Escape); because details open beside the list, the search, filters and tab stay in place underneath.

## 5. Expiry status and buckets

| Status | Meaning | Visual |
|---|---|---|
| Active | > 90 days to expiry | Neutral/green badge |
| Expiring Soon | 0–90 days to expiry, with a 0–30 / 31–60 / 61–90 bucket | Amber badge, with stronger emphasis for 0–30 |
| Expired | End date has passed | Red/grey badge |

- Status is **never shown by colour alone**. Every badge carries a text label, and the bucket is shown as text (e.g. "Expiring Soon · 0–30 days").
- The long-notice-period flag is a separate indicator (icon and text), not a status.

> **Build note.** The suggested colours above are superseded by the built tones (see **Colors** below): **Active is green**; **Expiring Soon takes its bucket's tone, red for 0–30, orange for 31–60, ochre for 61–90**; **Expired is slate**. The status pill now shows the **contract status**: **New** (blue), **In-progress** (violet), **Active** (green), **Terminated** (red) or **Expired** (slate). New, In-progress, Active and Terminated are set by users (every contract starts as New; changed in the details panel, each change audited); Expired is set automatically once the end date passes, except that a Terminated contract stays Terminated and a status a user chooses after the end date replaces Expired (choosing Expired again restores the automatic status). Terminated contracts show no expiry notification. Expiry windows are no longer a status: they appear as a separate expiry notification ("Expires in 0–30 days") in the bucket's tone, in the table and the details panel. The ">90 days" tab is labelled "Over 90 days" so it is not confused with the Active status. The filter row has a Status filter with all five statuses. Terminated contracts are not tracked for expiry: they have no expiry notification, are left out of the 0–30 / 31–60 / 61–90 / Over 90 days tabs and their counts, take the red status tone on the row edge, and get no 90-day alert. The Expired tab lists exactly the contracts shown as Expired.

## 6. Alert visibility

- The contract details show **alert history** from the audit trail: date sent, recipient, whether the shared-mailbox fallback was used, and the outcome.
- If no alert has been sent yet, show "No expiry alert sent yet".
- The list may show a small "alert sent" indicator per contract.
- Alerts go to an email sandbox/mock. The UI must not suggest that real email, Outlook or Teams delivery took place.

> **Build note.** The optional "alert sent" indicator was not built; alert state stays out of the table and appears only in the details panel.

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

> **Build note.** At tablet and small-laptop widths the build keeps every column; long cells wrap and the table container scrolls sideways if it must, rather than dropping columns. At 767px and below, rows become stacked labelled records that keep their bucket edge, the secondary filters fold behind a toggle, and the details panel fills the screen. See **Layout** below.

## 9. Not in this design

There are no create, edit, upload or approval screens, no renewal workflow, no document viewer, no AI assistant or chat, and no notification inbox beyond the per-contract alert history. See [PRODUCT.md §5](PRODUCT.md).

---

# Design System: Northstar Contracts

## Overview

**Creative North Star: "The Tabbed Filing Drawer"**

The portfolio reads like a well-kept filing cabinet. Expiry buckets are index tabs standing on the top edge of one drawer of contracts; every contract in the drawer carries its tab's colour on its leading edge. A graphite top bar sits over an off-white ground, and everything below it is hairline-ruled paper: dense, quiet, and sorted soonest-first.

Colour is reserved for meaning. The only hues in the interface are the five bucket tones, and they appear in a fixed grammar (solid swatch, 6px edge, tinted pill), always alongside text. Graphite is the single interactive accent. Depth comes from the graphite bar, the sunk-versus-raised tabs and hairline rules, not from shadows or cards.

Typography is one family, Public Sans, set small and tight with tabular figures throughout, so dates and day counts line up in columns. Hierarchy comes from weight (400 to 700) more than size.

**Key Characteristics:**
- Graphite top bar over an off-white ground; white drawer surface.
- Five index-tab tones (red, orange, ochre, green, slate) used only to signal expiry bucket.
- File-divider tabs attached to the table's top border; the selected tab joins the drawer.
- Hairline rules, no cards, no shadows on the table.
- Public Sans 400/500/600/700 with tabular figures everywhere.
- Authored 16px line icons (1.75 stroke, currentColor), never an icon font.

## Colors

A neutral, graphite-and-paper palette in which the only saturated colours are the five bucket tones.

### Primary
- **Filing Graphite** (`graphite`): the top bar, the primary button, the focus outline, text caret and native control accent. It is the system's only interactive accent.
- **Raised Graphite** (`graphite-raised`): hover state for graphite buttons and dark-bar buttons.
- **On Graphite** / **On Graphite Muted** (`on-graphite`, `on-graphite-muted`): text on the bar; muted is the user's role label.

### Bucket tones (Secondary)
Each tone is a family of three: **solid** (swatch and row edge, never text), **tint** (ground of a pill, the expiry block or a callout), **ink** (text on that tint). Components pick up a tone through a `tone-*` class that sets the family.

- **Index Red** (`red-solid` / `red-tint` / `red-ink`): Expiring 0–30 days. Also the error tone (invalid input border, error notice, missing-owner text, failed alert line).
- **Index Orange** (`orange-solid` / `orange-tint` / `orange-ink`): Expiring 31–60 days. Also the attention tone: attention-column warnings (orange icon, orange-ink text) and the notice-period callout.
- **Index Ochre** (`ochre-solid` / `ochre-tint` / `ochre-ink`): Expiring 61–90 days. Ochre tint is also the text-selection colour.
- **Index Green** (`green-solid` / `green-tint` / `green-ink`): Active (more than 90 days).
- **Index Slate** (`slate-solid` / `slate-tint` / `slate-ink`): Expired. Slate tint is also the ground of the neutral sign-in notice.
- **Neutral tone** (`tone-neutral`): graphite solid, sunk-grey tint, ink text. The All tab carries this tone but shows no swatch.

Where each tone appears: the tab swatch (10px square), the 6px row edge in the table (and on stacked phone records), the status pill in the table and panel, and the expiry block at the top of the details panel (tint ground, figure in tone ink, pill reset to white).

### Neutral
- **Ground** (`ground`): page background behind everything below the bar.
- **Surface** (`surface`): the drawer (table), side panel, inputs, buttons, selected tab, sign-in form.
- **Sunk** (`surface-sunk`): unselected tabs, skeleton bars, neutral callout.
- **Hover / Selected** (`surface-hover`, `surface-selected`): table row hover and the open contract's row; button hover.
- **Ink** (`ink`): body text. **Muted** (`muted`): column headers, field labels, secondary lines, counts.
- **Rule** (`rule`): drawer border, tab borders, input borders, header underline, panel section rules. **Soft Rule** (`rule-soft`): row dividers and alert-history dividers.

### Named Rules
**The Index Tab Rule.** A bucket colour appears only as a solid swatch or edge, or as a tint with its own ink on top. Solid tones never carry text, and tones are never used for decoration.

**The Never By Colour Alone Rule.** Every tone sits next to text that names it: the tab label, the pill label, the days figure.

**The Graphite Accent Rule.** There is no brand hue. Interaction (primary action, focus, caret, checked controls) is graphite.

## Typography

**Body Font:** Public Sans (self-hosted, weights 400/500/600/700), falling back to system-ui, -apple-system, Segoe UI, sans-serif.

**Character:** One sober, government-grade sans used at small sizes. Weight carries hierarchy; tabular figures keep columns of dates and day counts aligned.

### Hierarchy
- **Figure** (700, 1.625rem, 1.1): the days-remaining figure in the expiry block. The largest type in the product.
- **Headline** (700, 1.375rem, 1.2, -0.01em): the page heading.
- **Title** (700, 1.25rem, 1.25): the contract title in the side panel; state headings in the panel.
- **Body** (400, 0.875rem, 1.45): default text, inputs, table cells.
- **Body small** (0.8125rem): buttons and tabs (600), result count, pager, panel facts, callouts, alert history.
- **Label** (600, 0.75rem): column headers, field labels, pills, contract subtitle, attention lines, phone record labels.
- **Section label** (700, 0.75rem, 0.06em, uppercase, muted): panel section headings ("Dates and terms", "Ownership"), each with a rule beneath.
- **Product name** (700, 1rem, 0.01em) in the bar, and the **Sample data badge** (700, 11px, 0.08em, uppercase, graphite on white).

### Named Rules
**The Tabular Figures Rule.** `font-variant-numeric: tabular-nums` is set on the body; every date, count and amount inherits it. Day counts are bold (700); past-due counts drop to muted 600.

## Layout

A full-width app shell: a 52px graphite bar, then a single grid. With no contract open the workspace is one column; opening a contract adds a 400px side panel column on the right, sticky and full-height.

The main column has 24px top, 32px side and 48px bottom padding. Inside it, stacked in order: heading row (heading left, live result count right, baseline-aligned), one wrapping filter row (search grows from 260px to a 340px max; selects at least 170px), then the tab row 24px below, sitting directly on the drawer's top border, then the drawer (table), then the pager right-aligned 16px below.

Spacing runs on a 4px base (4, 8, 12, 16, 20, 24, 32, 48). Table cells are 10px by 12px; the side panel pads 24px top, 28px sides, 32px bottom, with 32px between its sections.

Responsive behaviour as built:
- **Panel open, or at 1280px and below:** long cells (supplier, contract title, attention lines) wrap instead of truncating hard; cell side padding tightens to 10px when the panel is open.
- **1180px and below:** the tab row stacks, with its note above the tabs; tabs scroll horizontally with fade masks at the overflowing edge.
- **1024px and below:** the side panel becomes a fixed overlay from the right (max 400px wide, full dynamic height) over the list; main padding becomes 24px all round.
- **767px and below:** bar padding 16px and the user name and role are hidden; filters become a two-column grid with search plus a Filters toggle, the other filters folding beneath; tab units ("days") are dropped; table rows become stacked labelled records, each keeping a 6px bucket edge on its left, with transparent cells and the selected record tinted surface-selected as a whole; the panel goes full width; panel facts stack label over value.

## Elevation & Depth

Flat by default. Depth comes from tone and line: the graphite bar against the off-white ground, sunk grey tabs against the white selected tab, and 1px rules. The drawer, tabs, pills and panel carry no shadow.

### Shadow Vocabulary
- **Overlay panel** (`box-shadow: -8px 0 28px rgba(31, 37, 43, 0.18)`): only when the side panel floats over the list at 1024px and below.

### Named Rules
**The One Overlay Shadow Rule.** A shadow appears only on a surface that actually floats over content. Docked surfaces stay flat.

## Shapes

Small, near-square corners. Controls, the expiry block, callouts, notices and the sign-in form use 4px; pills use 3px; swatches, skeleton bars and the Sample data badge use 2px. Tabs round only their top corners (3px 3px 0 0) and have no bottom border, so the selected tab drops 1px to merge with the drawer. The drawer itself is square-cornered with a 1px rule border. The 6px row edge is a full-height colour column with no rounding.

The direction contract described the tabs as square-cornered; the build gives them a 3px top radius, and the build is the record.

## Components

### Top bar
Graphite, 52px tall, 24px side padding. Product name, then the white **Sample data** badge (always present), then, pushed right, the user name, muted role and a **Sign out** button in the on-dark style (transparent with a 35% white border; hover raises to graphite-raised; focus outline turns white).

### Buttons
- **Shape:** gently squared (4px).
- **Default:** white with a 1px rule border, 34px tall, 12px side padding, 600 body-small text; hover goes to surface-hover.
- **Primary:** graphite fill, white text, 40px tall (sign-in submit); hover graphite-raised.
- **Quiet:** borderless and transparent (pager previous/next).
- **Icon:** 32px square, transparent (panel close).
- **Disabled:** 50% opacity, not-allowed cursor.
- **Focus (all controls):** 2px graphite outline at 2px offset.

### Inputs / Fields
- **Style:** 36px tall, white, 1px rule border, 4px radius, 12px side padding, body size; labels above in 600 12px muted.
- **Search:** leading 16px search icon at 10px, text inset 32px.
- **Invalid:** border turns red-solid; the error line beneath is red-ink 600.

### File-divider tabs (signature)
One tab per bucket: All, 0–30, 31–60, 61–90, Active, Expired. Each bucket tab has a 10px tone swatch (All has none), the label and a muted whole-portfolio count. Arrow keys move between tabs. Unselected tabs are sunk grey with a rule border on three sides; hover darkens slightly. The selected tab is white, drops 1px to sit on the drawer border, and its count turns ink 700. Focus outline is drawn inset (-3px). When the row overflows, it scrolls without a visible scrollbar and fades at the clipped edge.

### Drawer and table (signature)
A white, square, 1px-ruled container. Headers are 600 12px muted with a rule beneath; rows are divided by soft rules. The first column is the 6px bucket edge in the row's solid tone. Rows are clickable: on devices with a real pointer (`hover: hover`) hover tints the cells surface-hover, and the open contract's cells are surface-selected (the edge keeps its colour). In the 767px stacked layout, cells stay transparent and a selected record tints the whole record instead. The contract cell is the link (600) with the title beneath in muted 12px. Days left is right-aligned and bold. While reloading, the body fades to 55% opacity over 120ms.

### Status pill
Tone tint ground, tone ink text, 600 12px, 3px radius, 3px by 8px padding. Text is always the status name, with the bucket for expiring contracts.

### Attention list
A tight list in the Attention column: 14px orange warning icon plus orange-ink 600 12px text per condition (missing owner, notice period over 90 days). Empty when nothing needs attention (screen readers hear "None"; on phones the cell is hidden).

### States and pager
Empty and error states are centred in the drawer (48px vertical padding): a 600 title, a muted body up to 60ch, and an action. Loading uses grey skeleton bars in a four-column rhythm. The pager is right-aligned body-small: muted range, quiet previous/next buttons, muted page indicator.

### Contract side panel
White, 1px left rule, 400px, sticky full-height, slides in from 16px right with a fade (220ms, `cubic-bezier(0.16, 1, 0.3, 1)`). Header: title (Title style), identifier in ink 600 and category, supplier in muted. Then the **expiry block**: tone tint ground, 4px radius, the days figure in tone ink, then the pill (on white) and end date. Then callouts, then sections with uppercase section labels and a rule: **facts** (132px muted label column, value column), ownership, and **alert history** (items separated by soft rules; a failed outcome line in red-ink 600). Focus moves to the title when a contract opens; Escape closes.

### Callouts and notices
- **Callout:** orange tint, orange-ink 500 body-small text, 16px leading icon, 4px radius (the notice-period warning). **Neutral callout:** sunk grey with ink text (missing owner, shared mailbox).
- **Notice:** slate tint (sign-in information); **error notice:** red tint with red-ink 600.

### Sign-in
A single 400px white form, 1px rule border, 4px radius, 32px padding, placed 72px from the top of the ground; full-width inputs and a full-width primary button; a muted 12px note.

### Icons
Authored inline SVGs on a 16px grid, 1.75 stroke, round caps and joins, `currentColor`, always `aria-hidden` beside text. The favicon is a vector graphite tile with a white folder and four index-tone bars.

### Motion
Two motions only: the panel slide-in (220ms, ease-out) and the table busy fade (120ms). Both are removed under `prefers-reduced-motion: reduce`.

## Do's and Don'ts

### Do:
- **Do** give every contract its bucket tone in all three places it appears: tab swatch, 6px row edge, tinted pill.
- **Do** put tone text only on the tone's tint, using the tone's ink (for example red-ink on red-tint).
- **Do** use graphite for the primary action, focus outline and control accents.
- **Do** attach the bucket tabs to the drawer's top edge so the selected tab merges with the table.
- **Do** keep figures tabular and day counts bold; show dates in full.
- **Do** keep depth flat; use the overlay shadow only when the panel floats over the list.
- **Do** keep icons authored, 16px, 1.75 stroke, currentColor, next to a text label.

### Don't:
- **Don't** use a bucket tone for anything other than expiry bucket, error (red) or attention (orange).
- **Don't** set text in a solid tone or show a tone without its text label.
- **Don't** introduce a brand or accent hue beyond graphite.
- **Don't** wrap contracts or counts in cards or KPI tiles; the drawer table is the container and the tabs are the summary.
- **Don't** add shadows to the table, tabs, pills or docked panel.
- **Don't** add a second type family; hierarchy comes from Public Sans weights.
