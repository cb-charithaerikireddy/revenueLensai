# `subscription_histories` Table Metadata

## Overview

The `subscription_histories` table is a **time-series fact table** that stores point-in-time snapshots of subscription states. It is the **core table for all MRR (Monthly Recurring Revenue) analytics**.

**Purpose:** Track subscription MRR over time for revenue analytics, churn analysis, and growth metrics.

**Row Meaning:** Each row represents a subscription's state during a specific time period (`period_start` to `period_end`).

---

## Schema

```sql
CREATE TABLE subscription_histories (
  id                          BIGINT NOT NULL,           -- Unique record ID
  data_source_id              BIGINT NOT NULL,           -- Multi-tenant identifier
  business_entity_id          BIGINT NOT NULL DEFAULT 1, -- Business entity for multi-entity sites
  subscription_id             BIGINT NOT NULL,           -- FK to subscriptions table
  currency_code               VARCHAR(3) NOT NULL,       -- ISO currency code (USD, EUR, etc.)
  mrr                         DECIMAL(29,9) NOT NULL,    -- Monthly Recurring Revenue
  non_recurring_mrr           DECIMAL(29,9),             -- One-time charges (normalized monthly)
  metered_mrr                 DECIMAL(29,9),             -- Usage-based charges (normalized monthly)
  status                      VARCHAR(50) NOT NULL,      -- Subscription status at this time
  cancel_reason               VARCHAR(500),              -- Reason for cancellation
  cancel_reason_code          VARCHAR(300),              -- Cancellation reason code
  period_start                TIMESTAMP,                 -- When this state began
  period_end                  TIMESTAMP,                 -- When this state ended (NULL if current)
  is_cmrr                     BOOLEAN NOT NULL DEFAULT FALSE, -- TRUE for contracted MRR
  history_rule                INT,                       -- Why this record was created
  discount                    DECIMAL(29,9),             -- Recurring discount amount
  non_recurring_discount_mrr  DECIMAL(29,9),             -- One-time discount amount
  metered_discount_mrr        DECIMAL(29,9),             -- Metered discount amount
  contract_term_handle        VARCHAR(150),              -- Contract term identifier
  
  PRIMARY KEY (id, data_source_id),
  FOREIGN KEY (subscription_id, data_source_id) REFERENCES subscriptions(id, data_source_id)
);
```

---

## Column Reference

### Key Identifiers

| Column | Type | Description |
|--------|------|-------------|
| `id` | BIGINT | Unique history record ID |
| `subscription_id` | BIGINT | **Foreign key to `subscriptions` table** - use for JOINs |
| `data_source_id` | BIGINT | Multi-tenant ID (always filter by this for queries) |
| `business_entity_id` | BIGINT | Business entity ID (for multi-business-entity sites) |

### Revenue Fields (Most Important)

| Column | Type | Unit | Description |
|--------|------|------|-------------|
| `mrr` | DECIMAL(29,9) | Currency (e.g., USD) | **Monthly Recurring Revenue** - the primary metric |
| `non_recurring_mrr` | DECIMAL(29,9) | Currency | One-time charges normalized to monthly |
| `metered_mrr` | DECIMAL(29,9) | Currency | Usage-based charges normalized to monthly |
| `discount` | DECIMAL(29,9) | Currency | Discount on recurring charges |
| `non_recurring_discount_mrr` | DECIMAL(29,9) | Currency | Discount on one-time charges |
| `metered_discount_mrr` | DECIMAL(29,9) | Currency | Discount on metered charges |
| `currency_code` | VARCHAR(3) | ISO code | Currency of the subscription (USD, EUR, GBP, etc.) |

**Note:** MRR values are **already normalized to monthly**. A $1,200/year subscription has `mrr = 100.00`.

### Time Period

| Column | Type | Description |
|--------|------|-------------|
| `period_start` | TIMESTAMP | **When this subscription state began** |
| `period_end` | TIMESTAMP | **When this subscription state ended** (NULL = current/ongoing) |

### Status Fields

| Column | Type | Description |
|--------|------|-------------|
| `status` | VARCHAR(50) | Subscription status (see valid values below) |
| `cancel_reason` | VARCHAR(500) | Why subscription was cancelled (e.g., "NO_CARD", "FRAUD") |
| `cancel_reason_code` | VARCHAR(300) | Cancellation reason code |
| `is_cmrr` | BOOLEAN | `FALSE` = actual MRR, `TRUE` = contracted/committed MRR |

### Metadata

| Column | Type | Description |
|--------|------|-------------|
| `history_rule` | INT | Why this record was created (see codes below) |
| `contract_term_handle` | VARCHAR(150) | Contract term identifier (for contract billing) |

---

## Valid Values

### `status` Column

| Value | Meaning | MRR Impact |
|-------|---------|------------|
| `ACTIVE` | Subscription is active and billing | MRR counted |
| `TRIAL` | In trial period, not yet activated | MRR = 0 typically |
| `CANCELLED` | Subscription has been cancelled | Last MRR before churn |
| `PAUSED` | Temporarily paused | MRR = 0 during pause |
| `FUTURE` | Scheduled to start in future | Not active yet |
| `TRANSFERRED` | Transferred to another subscription | — |

### `history_rule` Column

| Code | Name | Meaning |
|------|------|---------|
| NULL | Normal | Standard billing period from invoice |
| 100 | Trial History | Trial period for subs with no activation |
| 200 | No Invoice at Activation | Gap between activation and first invoice |
| 300 | No Invoice Between Terms | Gap period with no invoice (MRR = 0) |
| 400 | No Invoice Before Sync | No invoice before ETL sync started |
| 500 | Invalid Invoice After Sync | Prorated invoice ends after sync |
| 600 | Invalid Invoice Before Sync | Prorated invoice ends before sync |
| 700 | Prorated Then Gap | Prorated invoice followed by gap |
| 800 | Prorated Then Valid | Prorated invoice followed by valid invoice |
| **900** | **Currency Change (New)** | New subscription created due to currency change |
| **1000** | **Currency Change (Cancel)** | Old subscription cancelled due to currency change |
| 1100 | Overridden | History record was manually overridden |

---

## Relationships

```
customers (id)
    │
    └──► subscriptions (customer_id) ──► subscription_histories (subscription_id)
                                                    │
                                                    └──► JOIN with monthly_calendars
                                                         for time-series analysis
```

### Key JOINs

```sql
-- Join to subscriptions for customer_handle, plan info
subscription_histories sh
INNER JOIN subscriptions s ON sh.subscription_id = s.id AND sh.data_source_id = s.data_source_id

-- Join to customers for customer details
subscription_histories sh
INNER JOIN subscriptions s ON sh.subscription_id = s.id
INNER JOIN customers c ON s.customer_id = c.id

-- Join to monthly_calendars for time-series reports
monthly_calendars mc
INNER JOIN subscription_histories sh 
  ON mc.cal_date BETWEEN sh.period_start AND COALESCE(sh.period_end, CURRENT_DATE)
```

---

## Derived Columns (Computed at Query Time)

These columns are **not stored** but computed in reports using window functions:

| Derived Column | Calculation | Description |
|----------------|-------------|-------------|
| `prev_mrr` | `LAG(mrr) OVER (PARTITION BY subscription_id ORDER BY period_start)` | Previous period's MRR |
| `mrr_diff` | `mrr - prev_mrr` | Change in MRR |
| `prev_status` | `LAG(status) OVER (...)` | Previous status |
| `mrr_status` | Complex CASE logic | `NEW`, `EXPANSION`, `CONTRACTION`, `NA` |
| `mrr_sub_status` | Complex CASE logic | `NEW`, `UPGRADE`, `DOWNGRADE`, `REACTIVE`, `CANCEL_FROM_PAID`, etc. |

### `mrr_status` Values

| Value | Meaning |
|-------|---------|
| `NEW` | New subscription with MRR > 0 |
| `EXPANSION` | MRR increased (upgrade, reactivation) |
| `CONTRACTION` | MRR decreased (downgrade, cancellation) |
| `NA` | No change or not applicable |

### `mrr_sub_status` Values

| Value | Meaning |
|-------|---------|
| `NEW` | Brand new paying subscription |
| `UPGRADE` | Plan upgrade (MRR increased) |
| `DOWNGRADE` | Plan downgrade (MRR decreased) |
| `FREE_TO_PAID` | Converted from free to paid |
| `REACTIVE` | Reactivated after cancellation |
| `CANCEL_FROM_PAID` | Cancelled from paid status |
| `CANCEL_FROM_FREE` | Cancelled from free status |
| `CANCEL_FROM_TRIAL` | Cancelled during trial |
| `PAUSE_FROM_PAID` | Paused from paid status |
| `PAUSE_TO_PAID` | Resumed from pause to paid |

---

## Common Query Patterns

### 1. Total MRR at a Point in Time

```sql
SELECT SUM(mrr) as total_mrr
FROM subscription_histories
WHERE status = 'ACTIVE'
  AND period_start <= '2026-01-31'
  AND (period_end IS NULL OR period_end > '2026-01-31')
  AND is_cmrr = FALSE;
```

### 2. Monthly MRR Trend (Join with Calendar)

```sql
SELECT 
  DATE_TRUNC('month', mc.cal_date) as month,
  SUM(sh.mrr) as total_mrr
FROM monthly_calendars mc
INNER JOIN subscription_histories sh 
  ON mc.cal_date BETWEEN sh.period_start AND COALESCE(sh.period_end, '9999-12-31')
WHERE sh.status = 'ACTIVE'
  AND sh.is_cmrr = FALSE
GROUP BY 1
ORDER BY 1;
```

### 3. Net MRR Growth (New - Churn)

```sql
SELECT 
  DATE_TRUNC('month', period_start) as month,
  SUM(CASE WHEN mrr_sub_status = 'NEW' THEN mrr_diff END) as new_mrr,
  SUM(CASE WHEN mrr_sub_status = 'CANCEL_FROM_PAID' THEN ABS(mrr_diff) END) as churned_mrr,
  SUM(CASE WHEN mrr_sub_status = 'UPGRADE' THEN mrr_diff END) as upgrade_mrr,
  SUM(CASE WHEN mrr_sub_status = 'DOWNGRADE' THEN ABS(mrr_diff) END) as downgrade_mrr
FROM (
  SELECT *,
    mrr - LAG(mrr) OVER (PARTITION BY subscription_id ORDER BY period_start) as mrr_diff
    -- mrr_sub_status computed via CASE logic
  FROM subscription_histories
) sub
GROUP BY 1;
```

### 4. Churn Analysis by Reason

```sql
SELECT 
  cancel_reason,
  COUNT(*) as churn_count,
  SUM(mrr) as churned_mrr
FROM subscription_histories
WHERE status = 'CANCELLED'
  AND period_start >= '2026-01-01'
GROUP BY cancel_reason
ORDER BY churned_mrr DESC;
```

### 5. Active Subscriptions by Currency

```sql
SELECT 
  currency_code,
  COUNT(DISTINCT subscription_id) as sub_count,
  SUM(mrr) as total_mrr
FROM subscription_histories
WHERE status = 'ACTIVE'
  AND period_end IS NULL
  AND is_cmrr = FALSE
GROUP BY currency_code;
```

---

## Important Notes for Analysts

1. **Always filter by `data_source_id`** - This is a multi-tenant table
2. **Use `is_cmrr = FALSE`** for actual MRR (not contracted)
3. **MRR is already monthly-normalized** - Don't divide by billing period
4. **`period_end IS NULL`** means the record is current
5. **Join with `monthly_calendars`** for time-series reports
6. **Currency matters** - Use `currency_code` to group or filter by currency
7. **`history_rule = 900 or 1000`** indicates currency change - handle specially to avoid double-counting

---

## Related Tables

| Table | Relationship | Use For |
|-------|--------------|---------|
| `subscriptions` | `subscription_id` FK | Customer handle, plan info, current state |
| `customers` | Via subscriptions | Customer name, email, country, segment |
| `monthly_calendars` | JOIN on date range | Time-series analysis |
| `products` | Via subscriptions | Plan names, pricing |
| `subscription_component_histories` | Same subscription_id | Line-item level MRR breakdown |

---

## How This Table Is Built

The `subscription_histories` table is populated through ETL from Chargebee:

1. **From Invoices:** Each invoice creates a history record with:
   - `period_start` / `period_end` from invoice billing dates
   - `mrr` normalized from invoice line items
   - `status` = ACTIVE

2. **From Subscription Events:**
   - Trial start → TRIAL record
   - Activation → ACTIVE record
   - Cancellation → CANCELLED record
   - Pause → PAUSED record

3. **Gap Handling:** Periods without invoices create zero-MRR records with appropriate `history_rule`

4. **MRR Normalization:** All billing periods are converted to monthly:
   - Annual $1,200 → MRR $100
   - Quarterly $300 → MRR $100
   - Weekly $25 → MRR ~$108.33
