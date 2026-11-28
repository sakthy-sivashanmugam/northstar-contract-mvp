# PRODUCT.md — Northstar Supplier Contract Management MVP

> Source of truth for product scope. If code, tickets or AI suggestions conflict with this file, this file wins until it is formally changed by the team.

## 1. Problem context

Northstar's procurement team does not have a reliable, shared view of its supplier contracts and when they expire. As a result, contracts expire or auto-renew without anyone noticing. Notice periods are missed, and procurement and business stakeholders find out about upcoming expiries too late to act.

The MVP gives one read-only view of supplier contracts. It shows each contract's expiry position and sends a single, auditable reminder 90 days before expiry.

## 2. Target users

| User | Need |
|---|---|
| **Procurement User** | Find any supplier contract quickly, see which contracts are expiring and when, and receive a timely reminder so they can act before expiry. |
| **Business Owner** | Look up the contracts relevant to them and understand their status and expiry date without asking Procurement. |

## 3. Primary user journey

```
View Contracts → Search / Filter → View Contract Details → View Expiry Status → Receive 90-day expiry reminder
```

## 4. Approved MVP scope

1. **View supplier contracts**: a list of contracts with their key fields.
2. **Search / filter contracts**: narrow the list by search text and by status / expiry bucket.
3. **View contract details**: a single contract's full record.
4. **Expiry status**: each contract is shown as **Active**, **Expiring Soon** or **Expired**.
5. **Expiry buckets**: contracts expiring soon are grouped into **0–30**, **31–60** and **61–90** days to expiry.
6. **90-day expiry alert**: generate an alert when a contract reaches 90 days before its end date.
7. **Alert only once per contract**: a contract never receives a duplicate 90-day alert.
8. **Catch-up**: if the scheduled job missed the exact 90-day date (e.g. downtime), the next run still alerts eligible contracts that were not yet alerted.
9. **Shared-mailbox fallback**: if a contract has no Procurement Owner, the alert goes to the procurement shared mailbox.
10. **Long notice-period flag**: contracts whose notice period is **greater than 90 days** are visibly flagged, because a 90-day reminder is too late for them.
11. **Alert audit trail**: every alert generated is recorded (contract, recipient, fallback used or not, timestamp, outcome).
12. **Sample data**: the MVP runs on representative sample contract data, not real contracts.

Notifications go to an **email sandbox/mock only**. No real email is sent.

## 5. Explicitly out of scope

- Contract creation
- Contract upload
- Supplier onboarding
- Full renewal workflow
- Approval workflow
- SAP / ERP integration
- AI / LLM features
- RAG
- MCP
- Vector database
- Contract document management / versioning
- Real Outlook / Teams integration
- Production deployment

Anything not listed in §4 is out of scope by default. New ideas go to a backlog and do not go into the MVP.

## 6. Acceptance criteria (concise)

### View contracts
- The contract list shows sample contracts with at least supplier, contract identifier/title, end date, status and Procurement Owner.
- The list loads with no manual setup beyond running the seed.

### Search / filter
- Searching by text narrows the list to matching contracts.
- Filtering by status (Active / Expiring Soon / Expired) and by expiry bucket (0–30 / 31–60 / 61–90) returns only matching contracts.
- Search and filters can be combined and cleared.
- If no contracts match, the user sees a clear empty state, not an error.

### Contract details
- Selecting a contract opens its details, including dates, notice period, owners, status, bucket and alert history.
- Requesting a contract that does not exist returns a clear "not found" response.

### Expiry status and buckets
- Status and bucket are calculated from the contract end date relative to the current date. They are never entered by hand.
- **Expired**: the end date is in the past.
- **Expiring Soon**: the end date is within the next 90 days. The contract also gets exactly one bucket: 0–30, 31–60 or 61–90.
- **Active**: the end date is more than 90 days away.
- Boundary days (0, 30, 31, 60, 61, 90, 91) are covered by automated tests.

### 90-day alert
- When the alert job runs, every non-expired contract that is within 90 days of its end date and has not yet been alerted gets exactly one alert.
- Running the job again (same day or later) creates no duplicate alert for that contract.
- A contract that passed its 90-day point while the job was not running is alerted on the next run (catch-up). The alert is not dropped.
- If the Procurement Owner is missing, the alert goes to the shared mailbox, and the audit record shows that the fallback was used.
- Alerts are delivered only to the email sandbox/mock.

### Notice-period flag
- Contracts with a notice period greater than 90 days are flagged in the list and in the details.
- Contracts with a notice period of exactly 90 days or less are not flagged.

### Audit trail
- Each generated alert creates an audit record: contract, recipient, whether the fallback was used, timestamp and delivery outcome.
- Audit records are append-only through the application.
- A contract's alert history is visible from its details.
