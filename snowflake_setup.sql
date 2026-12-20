CREATE DATABASE IF NOT EXISTS VENTURAX;
USE DATABASE VENTURAX;
CREATE SCHEMA IF NOT EXISTS MAIN;
USE SCHEMA MAIN;

CREATE OR REPLACE TABLE MARKET_DATA (
  NICHE STRING, CITY STRING,
  AVG_CUSTOMERS_PER_DAY NUMBER, AVG_TICKET NUMBER, AVG_MARGIN_PCT NUMBER,
  AVG_RENT NUMBER, DEMAND_TREND STRING, SOURCE STRING, UPDATED_ON DATE
);
CREATE OR REPLACE TABLE COST_DATA (
  NICHE STRING, SETUP_COST NUMBER, LICENCE_COST NUMBER, AVG_STAFF_COST NUMBER, OTHER_MONTHLY NUMBER
);
CREATE OR REPLACE TABLE COMPETITORS (AREA STRING, CITY STRING, NICHE STRING, COMPETITOR_COUNT NUMBER, SOURCE STRING);
CREATE OR REPLACE TABLE SAVED_REPORTS (ID STRING DEFAULT UUID_STRING(), CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP(), QUERY VARIANT, RESULT VARIANT);

INSERT INTO MARKET_DATA VALUES
 ('cafe','Jaipur',65,160,50,35000,'stable','curated demo','2026-12-01'),
 ('kirana','Jaipur',90,250,14,20000,'stable','curated demo','2026-12-01'),
 ('salon','Jaipur',18,450,65,25000,'stable','curated demo','2026-12-01'),
 ('medical','Jaipur',60,320,18,25000,'stable','curated demo','2026-12-01'),
 ('mobile','Jaipur',10,1800,15,22000,'stable','curated demo','2026-12-01'),
 ('cloud','Jaipur',45,280,38,18000,'stable','curated demo','2026-12-01'),
 ('stationery','Jaipur',70,120,25,18000,'stable','curated demo','2026-12-01'),
 ('clothing','Jaipur',11,1100,35,30000,'stable','curated demo','2026-12-01');

-- Expand the curated Jaipur baseline across all demo cities.
-- These values use the same demand and rent factors as the frontend demo dataset.
INSERT INTO MARKET_DATA
SELECT b.NICHE, c.CITY,
       ROUND(b.CUST * c.DEMAND),
       b.TICKET,
       b.MARGIN_PCT,
       ROUND(b.RENT * c.RENT_FACTOR / 100) * 100,
       'stable',
       'curated demo',
       '2026-12-01'
FROM (
  SELECT * FROM (VALUES
    ('cafe',65,160,50,35000),
    ('kirana',90,250,14,20000),
    ('salon',18,450,65,25000),
    ('medical',60,320,18,25000),
    ('mobile',10,1800,15,22000),
    ('cloud',45,280,38,18000),
    ('stationery',70,120,25,18000),
    ('clothing',11,1100,35,30000)
  ) AS t(NICHE,CUST,TICKET,MARGIN_PCT,RENT)
) b
CROSS JOIN (
  SELECT * FROM (VALUES
    ('Delhi',1.8,1.30),
    ('Mumbai',2.6,1.40),
    ('Bengaluru',1.7,1.25),
    ('Pune',1.3,1.10),
    ('Indore',0.9,0.95),
    ('Kota',0.65,0.70),
    ('Jodhpur',0.75,0.75)
  ) AS t(CITY,RENT_FACTOR,DEMAND)
) c;
INSERT INTO COST_DATA VALUES
 ('cafe',450000,15000,55000,20000),
 ('kirana',400000,15000,18000,8000),
 ('salon',600000,15000,45000,12000),
 ('medical',700000,15000,25000,10000),
 ('mobile',600000,15000,20000,8000),
 ('cloud',350000,15000,40000,25000),
 ('stationery',300000,15000,15000,6000),
 ('clothing',900000,15000,30000,10000);
-- Add other cities the same way (rent/demand differ). Cities with no rows -> frontend falls back to demo data.
