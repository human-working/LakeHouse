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
SELECT i.customer, i.due_date, i.invoice_number, i.a
FROM demo.silver.invoices i
WHERE i.due_date < current_date()
AND i.amount_due > 0
AND i.status = 'AUTHORISED'
ORDER BY days_overdue DESC;

-- Approved contracts and the remaining days, where the remaining dyas is less than 30 

CREATE OR REPLACE TABLE demo.gold.renew_contract
SELECT customer, contract_id, datediff(current_date(), end_date) AS days_until_renew
FROM demo.silver.contracts
WHERE datediff(current_date(), end_date) < 30 AND is_signed = true 

-- All approved deals that have not been invoiced yet 

CREATE OR REPLACE TABLE demo.gold.deal_notinvoiced AS
SELECT d.customer, d.deal_name, d.deal_amount
FROM demo.silver.deals d
LEFT JOIN demo.silver.invoices i ON d.customer = i.customer
WHERE d.deal_stage = 'closedwon' AND i.invoice_number IS NULL;