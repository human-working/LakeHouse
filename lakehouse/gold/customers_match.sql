-- Customers whose name is written differently in HubSpot and Xero, checked by hand
CREATE OR REPLACE TABLE demo.silver.customer_match AS
SELECT * FROM VALUES
  ('CITY AGENCY',             'City Agency'),
  ('City Limousines Inc.',    'City Limousines'),
  ('Marine Systems Ltd',      'Marine Systems'),
  ('Hamilton Smith Limited',  'Hamilton Smith Pty'),
  ('Port and Philip Freight', 'Port Phillip Freight')
AS t(hubspot_name, xero_name);