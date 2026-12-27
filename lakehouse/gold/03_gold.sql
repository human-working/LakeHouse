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
-- TODO: add the amount owed and the number of days overdue
CREATE OR REPLACE TABLE demo.gold.invoice_check AS
SELECT i.customer, i.due_date, i.invoice_number
FROM demo.silver.invoices i
WHERE i.due_date < current_date()
  AND i.amount_due > 0
  AND i.status = 'AUTHORISED';
