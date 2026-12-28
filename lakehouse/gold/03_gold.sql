-- Gold: tables that answer business questions.
-- Run silver/02_silver.sql and the contracts_to_silver notebook first.

-- Won deals where the contract hasn't been signed
CREATE OR REPLACE TABLE demo.gold.contract_notsigned AS
SELECT d.customer, d.deal_name, d.deal_amount, c.contract_id, c.total_value, c.is_signed
FROM demo.silver.deals d
LEFT JOIN demo.silver.contracts c ON d.customer = c.customer
WHERE d.deal_stage = 'closedwon' AND c.is_signed = false;

-- Won deals with no contract on file
CREATE OR REPLACE TABLE demo.gold.contract_notfiled AS
SELECT d.customer, d.deal_name, d.deal_amount, c.contract_id, c.total_value, c.is_signed
FROM demo.silver.deals d
LEFT JOIN demo.silver.contracts c ON d.customer = c.customer
WHERE d.deal_stage = 'closedwon' AND c.contract_id IS NULL;

-- Won deals where the contract value is different from the deal
CREATE OR REPLACE TABLE demo.gold.contract_value_mismatch AS
SELECT d.customer, d.deal_name, d.deal_amount, c.contract_id, c.total_value, c.is_signed
FROM demo.silver.deals d
LEFT JOIN demo.silver.contracts c ON d.customer = c.customer
WHERE d.deal_stage = 'closedwon' AND d.deal_amount != c.total_value;

-- Approved invoices that are past their due date and still have money owing

CREATE OR REPLACE TABLE demo.gold.invoice_check AS
SELECT i.customer, i.due_date, i.invoice_number,  datediff(current_date(), i.due_date) AS days_overdue
FROM demo.silver.invoices i
WHERE i.due_date < current_date()
AND i.amount_due > 0
AND i.status = 'AUTHORISED'
ORDER BY days_overdue DESC;

-- Approved contracts and the remaining days, where the remaining dyas is less than 30 

CREATE OR REPLACE TABLE demo.gold.renew_contract AS
SELECT customer, contract_id, datediff( end_date, current_date()) AS days_until_renew
FROM demo.silver.contracts
WHERE datediff(end_date, current_date()) < 30 AND datediff(end_date, current_date()) > 0  AND is_signed = true;

-- All approved deals that have not been invoiced yet 

CREATE OR REPLACE TABLE demo.gold.deal_notinvoiced AS
SELECT d.customer, d.deal_name, d.deal_amount
FROM demo.silver.deals d
LEFT JOIN demo.silver.customer_match m ON m.hubspot_name = d.customer
LEFT JOIN demo.silver.invoices i
  ON demo.silver.clean_name(i.customer) = demo.silver.clean_name(coalesce(m.xero_name, d.customer))
WHERE d.deal_stage = 'closedwon' AND i.invoice_number IS NULL;

-- Customer Summary Table 

CREATE OR REPLACE TABLE demo.gold.customer_summary AS
WITH deal_totals AS (
  SELECT customer, SUM(deal_amount) AS won_value_nzd
  FROM demo.silver.deals
  WHERE deal_stage = 'closedwon'
  GROUP BY customer
),
invoice_totals AS (
    SELECT demo.silver.clean_name(i.customer) AS customer_key, SUM (i.amount_paid) AS total_paid_aud, 
    SUM(i.amount_due) AS total_owed_aud, 
    SUM(CASE WHEN ? THEN i.amount_due ELSE 0 END) AS overdue_aud,
    MIN(CASE WHEN ? AND ? THEN i.due_date END) AS next_due_date
    FROM demo.silver.invoices i 
    WHERE i.status = "PAID" OR i.status = "AUTHORISED"
    GROUP BY customer_key
),
contract_totals AS (
    SELECT customer,
           collect_set(contract_type) AS contract_types,
           MIN(end_date) AS next_contract_end
    FROM demo.silver.contracts
    WHERE is_signed = true AND end_date >= current_date()
    GROUP BY customer
)
SELECT d.customer, d.won_value_nzd, i.total_paid_aud, i.overdue_aud, i.next_due_date,
i.total_owed_aud, c.contract_types, c.next_contract_end
FROM deal_totals d
LEFT JOIN demo.silver.customer_match m ON m.hubspot_name = d.customer
LEFT JOIN invoice_totals i
  ON i.customer_key = demo.silver.clean_name(coalesce(m.xero_name, d.customer))
LEFT JOIN contract_totals c ON c.customer = d.customer;