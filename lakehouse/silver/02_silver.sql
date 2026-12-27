-- Silver: cleaned tables with clear names and proper types.
-- Load the bronze tables first. silver.contracts is made by the contracts_to_silver notebook.

-- One row per HubSpot deal, from the newest snapshot, with the customer's name added
CREATE OR REPLACE TABLE demo.silver.deals AS
SELECT
  d.raw_json:properties.dealname               AS deal_name,
  c.raw_json:properties.name                   AS customer,
  CAST(d.raw_json:properties.amount AS DOUBLE) AS deal_amount,
  d.raw_json:properties.dealstage              AS deal_stage
FROM demo.hubspot_raw.deals d
LEFT JOIN demo.hubspot_raw.companies c
  ON  c.id = d.raw_json:associations.companies.results[0].id
  AND c.snapshot_at = (SELECT max(snapshot_at) FROM demo.hubspot_raw.companies)
WHERE d.snapshot_at = (SELECT max(snapshot_at) FROM demo.hubspot_raw.deals);

-- One row per invoice sent to a customer (ACCREC), from the newest snapshot
CREATE OR REPLACE TABLE demo.silver.invoices AS
SELECT
  raw_json:InvoiceNumber                         AS invoice_number,
  raw_json:Contact.Name                          AS customer,
  CAST(left(raw_json:DateString, 10) AS DATE)    AS invoice_date,
  CAST(left(raw_json:DueDateString, 10) AS DATE) AS due_date,
  raw_json:Status                                AS status,
  raw_json:CurrencyCode                          AS currency,
  CAST(raw_json:Total AS DOUBLE)                 AS total,
  CAST(raw_json:AmountPaid AS DOUBLE)            AS amount_paid,
  CAST(raw_json:AmountDue AS DOUBLE)             AS amount_due
FROM demo.xero_raw.invoices_json
WHERE raw_json:Type = 'ACCREC'
  AND snapshot_at = (SELECT max(snapshot_at) FROM demo.xero_raw.invoices_json);
