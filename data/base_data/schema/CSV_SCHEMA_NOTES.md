# CSV Data Schema Notes

**IMPORTANT:** The CSV files in `base_data/` are **denormalized exports**, not the normalized tables described in `table_schema.txt`.

## Actual CSV Structure

### subscription_histories.csv (90 columns - denormalized)

This CSV contains subscription data with customer and plan info already joined. Key columns:

| Column | Description |
|--------|-------------|
| `id` | Subscription ID |
| `handle` | Subscription handle |
| `customer_id` | FK to customers.id |
| `customer_handle` | Direct link to customers.handle (already joined!) |
| `current_plan_handle` | Current plan name (e.g., 'zendesk-starter-monthly-2019') |
| `initial_plan_handle` | Initial plan when subscription was created |
| `mrr` | Monthly Recurring Revenue |
| `cmrr` | Contracted MRR |
| `status` | Subscription status: 'ACTIVE', 'CANCELLED', 'TRIAL' |
| `currency_code` | Currency (USD, EUR, etc.) |
| `created_at` | When subscription was created |
| `activated_at` | When subscription was activated |
| `cancelled_at` | When cancelled (if applicable) |
| `cancel_reason` | Reason for cancellation |

**Note:** No JOINs needed to get customer_handle or plan info - they're already in the CSV!

### subscriptions.csv (denormalized with plan details)

Wide table with subscription + plan info joined.

| Column | Description |
|--------|-------------|
| `id` | Subscription ID |
| `customer_id` | FK to customers.id |
| `handle` | Subscription handle |
| `state` | Numeric state code |
| `name` | Plan name |
| `code` | Plan code |
| `price` | Plan price |

### customers.csv

| Column | Description |
|--------|-------------|
| `id` | Customer ID |
| `handle` | Customer handle |
| `first_name`, `last_name` | Customer name |
| `email` | Customer email |
| `company` | Company name |
| `country` | Country |
| `segment` | Customer segment |
| `geo` | Geographic region |

## JOIN Relationships (when needed)

```sql
-- subscription_histories to customers (via customer_id)
SELECT sh.*, c.company, c.segment
FROM subscription_histories sh
JOIN customers c ON sh.customer_id = c.id

-- subscription_histories to customers (via customer_handle)
SELECT sh.*, c.company, c.segment  
FROM subscription_histories sh
JOIN customers c ON sh.customer_handle = c.handle

-- subscriptions to customers
SELECT s.*, c.company
FROM subscriptions s
JOIN customers c ON s.customer_id = c.id
```

## Common Queries

```sql
-- Status distribution (no JOIN needed)
SELECT status, COUNT(*) as count, SUM(mrr) as total_mrr
FROM subscription_histories
GROUP BY status

-- Top plans by MRR (no JOIN needed - plan is in CSV)
SELECT current_plan_handle, COUNT(*) as subs, SUM(mrr) as mrr
FROM subscription_histories
WHERE status = 'ACTIVE'
GROUP BY current_plan_handle
ORDER BY mrr DESC

-- With customer details (JOIN to customers)
SELECT c.segment, COUNT(*) as subs, SUM(sh.mrr) as mrr
FROM subscription_histories sh
JOIN customers c ON sh.customer_id = c.id
WHERE sh.status = 'ACTIVE'
GROUP BY c.segment
```
