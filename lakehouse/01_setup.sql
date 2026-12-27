-- Run this first. It creates the places everything else is stored in.
--
-- Run order for the whole project:
--   1. 01_setup.sql
--   2. Upload the PDFs and JSON files to the volumes below
--   3. Notebooks: bronze/hubspot_to_bronze, bronze/xero_to_bronze, silver/contracts_to_silver
--   4. silver/02_silver.sql
--   5. gold/03_gold.sql

CREATE CATALOG IF NOT EXISTS demo;

-- Raw data, one schema per source
CREATE SCHEMA IF NOT EXISTS demo.bronze;
CREATE SCHEMA IF NOT EXISTS demo.hubspot_raw;
CREATE SCHEMA IF NOT EXISTS demo.xero_raw;

-- Cleaned data, then answers to business questions
CREATE SCHEMA IF NOT EXISTS demo.silver;
CREATE SCHEMA IF NOT EXISTS demo.gold;

-- Folders for uploaded files
CREATE VOLUME IF NOT EXISTS demo.bronze.contracts;    -- contract PDFs
CREATE VOLUME IF NOT EXISTS demo.hubspot_raw.files;   -- companies, contacts and deals JSON
CREATE VOLUME IF NOT EXISTS demo.xero_raw.files;      -- invoices JSON
