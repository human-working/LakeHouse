-- Customers whose name is written differently in HubSpot and Xero, checked by hand
CREATE OR REPLACE TABLE demo.silver.customer_match AS
SELECT * FROM VALUES
  ('CITY AGENCY',             'City Agency'),
  ('City Limousines Inc.',    'City Limousines'),
  ('Marine Systems Ltd',      'Marine Systems'),
  ('Hamilton Smith Limited',  'Hamilton Smith Pty'),
  ('Port and Philip Freight', 'Port Phillip Freight')
AS t(hubspot_name, xero_name);

-- General regex that matches names 
-- TO DO: develop regex that cleans data across tables?

CREATE OR REPLACE FUNCTION demo.silver.clean_name(name STRING)
RETURNS STRING
RETURN regexp_replace(
  trim(regexp_replace(lower(name), '[^a-z0-9]+', ' ')),
  '( (limited|ltd|pty|inc|llc))+$', ''
);

LEFT JOIN demo.silver.customer_match m ON m.hubspot_name = d.customer
LEFT JOIN demo.silver.invoices i
  ON demo.silver.clean_name(i.customer) = demo.silver.clean_name(coalesce(m.xero_name, d.customer))