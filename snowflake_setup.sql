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
 ('cafe',654000,5500,55000,20000),
 ('kirana',555000,2500,18000,8000),
 ('salon',522000,3000,45000,12000),
 ('medical',690000,5500,25000,10000),
 ('mobile',485000,1500,20000,8000),
 ('cloud',360000,4000,40000,25000),
 ('stationery',280000,1500,15000,6000),
 ('clothing',736000,2500,30000,10000);

CREATE OR REPLACE TABLE LOCALITY_DATA (
  AREA STRING, CITY STRING, NICHE STRING,
  AVG_CUSTOMERS_PER_DAY NUMBER, AVG_TICKET NUMBER, AVG_MARGIN_PCT NUMBER,
  AVG_RENT NUMBER, AVG_STAFF_COST NUMBER, OTHER_MONTHLY NUMBER, SETUP_COST NUMBER,
  DEMAND_TREND STRING, INSIGHT STRING, SOURCE STRING, UPDATED_ON DATE
);

-- Sanganer, Jaipur locality ingestion:
-- Monthly rent anchored to late-2026 Housing.com, 99acres & MagicBricks Sanganer/Pratap Nagar/Tonk Road listings;
-- operational metrics are Tier-2 Jaipur benchmarks calibrated for Sanganer.
INSERT INTO LOCALITY_DATA VALUES
 ('Sanganer','Jaipur','cafe',75,130,60,22000,26000,12000,654000,'growing','Tonk Road, Airport Road & Pratap Nagar coaching/college crowd drives evening footfall; main-road rent is 2-3x interior lanes.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','kirana',120,220,14,20000,15000,9000,555000,'stable','Dense residential colonies (Maruti Nagar, Kusal Nagar, Indira Gandhi Nagar); quick-commerce apps pressure margins—fresh items & credit help retention.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','salon',18,425,65,22000,35000,12000,522000,'growing','Rising South Jaipur residential density with steady wedding & festive spend; main bazaar lanes have limited parking.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','medical',80,300,20,20000,25000,8000,690000,'stable','Steady chronic & seasonal demand anchored by local clinics and hospitals near Sanganer & Pratap Nagar.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','mobile',30,550,25,18000,16000,6000,485000,'stable','Consistent accessory & repair demand from textile workers, students, and daily commuters; high competition in main bazaar.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','cloud',45,280,60,14000,35000,20000,360000,'growing','Basement/back-lane units (INR 12k-18k) cut occupancy cost while Swiggy/Zomato covers Pratap Nagar, Sitapura & Airport Road.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','stationery',65,70,35,12000,12000,6000,280000,'seasonal','School & Pratap Nagar coaching hub exam/admission cycles drive peaks; xerox/print services lift margins.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Sanganer','Jaipur','clothing',22,950,40,28000,24000,10000,736000,'seasonal','Sanganer textile & block-print kurti hub pulls wholesale and festive/wedding shoppers; narrow lanes limit parking.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','cafe',90,160,62,36000,30000,14000,750000,'growing','Evening youth hangouts around VT Road, Shipra Path, Patrakar Colony & City Park outperform daytime traffic.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','kirana',145,250,14,24000,16000,10000,650000,'stable','Dense RHB/RSEB colonies and PG residents; heavy Blinkit/Zepto coverage makes fresh dairy/produce & credit key.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','salon',20,550,65,35000,42000,14000,650000,'growing','Madhyam Marg & Shipra Path high-income households support premium grooming tickets and bridal spend.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','medical',95,350,20,30000,28000,9000,750000,'stable','Strong chronic-care repeat base near nursing homes & diagnostic centres along Madhyam Marg & Shipra Path.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','mobile',34,680,24,26000,18000,7000,550000,'stable','Proximity to New Sanganer Rd electronics market drives price comparison on phones; repair & accessories hold margin.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','cloud',55,310,60,14000,38000,20000,450000,'growing','2nd-floor/basement units in Sec 8 or Extension cut rent ~60% while reaching Mansarovar & Gopalpura hostels.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','stationery',75,75,35,16000,13000,7000,350000,'seasonal','Thadi Market PGs, schools & coaching test-series drive spiral binding, printouts & Apr/Jul peaks.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Mansarovar','Jaipur','clothing',26,1150,40,45000,28000,11000,950000,'seasonal','Madhyam Marg acts as South Jaipur family high street; shoppers expect boutique curation & festive/wedding stock.','Perplexity research (Housing.com/99acres/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','cafe',110,220,64,52000,40000,17000,1050000,'growing','Amrapali Marg & Queens Rd sustain specialty cafes; customers expect aesthetic seating and parking.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','kirana',135,320,15,32000,18000,11000,800000,'stable','Extremely high Blinkit/Instamart/Zepto penetration pushes kiranas toward organic, gourmet & fresh dairy SKUs.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','salon',24,820,68,52000,50000,16000,900000,'growing','Affluent catchment supports ₹800+ grooming tickets & bridal packages; strong national-chain competition.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','medical',100,440,20,40000,30000,10000,850000,'stable','Multi-specialty clinic belts near Nursery Circle & Chitrakoot drive chronic, derma & pediatric refills.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','mobile',34,920,24,35000,20000,8000,680000,'stable','Higher flagship smartphone share boosts margins on branded MagSafe accessories & same-day repairs.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','cloud',65,390,60,18000,40000,22000,550000,'growing','Basement/rear units in Chitrakoot/Girnar cut rent ~65% while tapping West Jaipur highest Swiggy/Zomato AOV.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','stationery',72,100,36,22000,14000,8000,380000,'seasonal','Proximity to major CBSE/IB schools lifts higher-margin art/craft kits & color printouts in Apr & Jun-Jul.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Vaishali Nagar','Jaipur','clothing',28,1750,42,65000,35000,14000,1250000,'seasonal','Amrapali Marg & Queens Rd form West Jaipur premier boutique hub; curated ethnic/Indo-western wear wins.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21');

INSERT INTO COMPETITORS VALUES
 ('Sanganer','Jaipur','cafe',25,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','kirana',65,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','salon',28,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','medical',30,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','mobile',35,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','cloud',18,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','stationery',18,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Sanganer','Jaipur','clothing',45,'Perplexity market estimate (2 km Sanganer radius; verify with OSM)'),
 ('Mansarovar','Jaipur','cafe',38,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','kirana',80,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','salon',40,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','medical',45,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','mobile',42,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','cloud',24,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','stationery',25,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Mansarovar','Jaipur','clothing',60,'Perplexity market estimate (2 km Mansarovar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','cafe',60,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','kirana',70,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','salon',65,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','medical',55,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','mobile',42,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','cloud',48,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','stationery',22,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Vaishali Nagar','Jaipur','clothing',85,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)');

CREATE OR REPLACE TABLE NICHE_DYNAMICS (
  NICHE STRING, DAYS_PER_MONTH NUMBER,
  RAMP_M1 FLOAT, RAMP_M2 FLOAT, RAMP_M3 FLOAT,
  AGGREGATOR_DRAG_PCT FLOAT, SEASONALITY VARIANT, SOURCE STRING
);

-- Working days (Rajasthan Shops Act 2026 relaxation), 3-month ramp-up, aggregator commission/packaging drag,
-- and 12-month Jan-Dec seasonality multipliers for Jaipur/Sanganer.
INSERT INTO NICHE_DYNAMICS
SELECT NICHE, DAYS_PER_MONTH, RAMP_M1, RAMP_M2, RAMP_M3, AGGREGATOR_DRAG_PCT, PARSE_JSON(SEASONALITY_JSON), SOURCE
FROM (VALUES
 ('cafe',30,0.38,0.58,0.78,8.0,'[1.05,1.02,1.00,0.95,0.82,0.80,0.92,1.00,1.00,1.12,1.18,1.12]','Perplexity research (Rajasthan Shops Act 2026 + Swiggy/Zomato benchmarks + Sanganer seasonality)'),
 ('kirana',30,0.48,0.70,0.88,0.0,'[1.02,1.00,1.02,1.00,0.98,0.95,1.00,1.02,1.00,1.15,1.12,1.02]','Perplexity research (Rajasthan Shops Act 2026 + Sanganer seasonality)'),
 ('salon',27,0.30,0.48,0.68,0.0,'[1.12,1.18,1.05,1.00,0.92,0.88,0.92,1.00,1.00,1.18,1.28,1.12]','Perplexity research (Jaipur wedding/Kharmas calendar + Tuesday off pattern)'),
 ('medical',30,0.40,0.62,0.82,0.0,'[1.08,1.00,0.98,1.00,1.02,1.02,1.12,1.15,1.10,1.00,1.00,1.02]','Perplexity research (Rajasthan Shops Act 2026 + monsoon/winter medical demand)'),
 ('mobile',27,0.38,0.58,0.78,0.0,'[0.95,0.95,0.95,0.98,0.92,0.90,0.95,1.00,1.02,1.20,1.20,1.05]','Perplexity research (Jaipur bazaar cycle + Oct/Nov festive peak)'),
 ('cloud',30,0.25,0.48,0.70,28.0,'[1.08,1.05,1.00,0.98,1.02,1.00,1.05,1.05,1.00,1.08,1.15,1.12]','Perplexity research (Swiggy/Zomato 25% comm+GST+pkg drag + heat delivery lift)'),
 ('stationery',26,0.48,0.72,0.92,0.0,'[1.05,1.10,1.15,1.25,0.88,0.95,1.18,1.10,1.00,0.98,0.92,0.92]','Perplexity research (Pratap Nagar coaching/school exam & admission cycle)'),
 ('clothing',27,0.32,0.50,0.70,0.0,'[1.08,1.15,1.00,0.92,0.82,0.80,0.88,1.05,1.02,1.30,1.32,1.12]','Perplexity research (Jaipur wedding/Kharmas + Teej/Diwali apparel peaks)')
) AS t(NICHE,DAYS_PER_MONTH,RAMP_M1,RAMP_M2,RAMP_M3,AGGREGATOR_DRAG_PCT,SEASONALITY_JSON,SOURCE);

CREATE OR REPLACE TABLE CAPEX_BREAKDOWN (
  NICHE STRING, DEPOSIT NUMBER, INTERIORS NUMBER, EQUIPMENT NUMBER,
  INVENTORY NUMBER, TOTAL_SETUP NUMBER, WORKING_CAP_2MO NUMBER, SOURCE STRING
);

-- Itemized Jaipur small-retail CAPEX (3-mo deposit + fit-out + equipment + opening stock + 2-mo working capital buffer)
INSERT INTO CAPEX_BREAKDOWN VALUES
 ('cafe',54000,300000,250000,50000,654000,102000,'Jaipur 2026 itemized retail CAPEX estimate (250 sq ft; deposit 3x rent)'),
 ('kirana',45000,150000,60000,300000,555000,68000,'Jaipur 2026 itemized retail CAPEX estimate (300 sq ft; deposit 3x rent)'),
 ('salon',42000,300000,120000,60000,522000,90000,'Jaipur 2026 itemized retail CAPEX estimate (250 sq ft; deposit 3x rent)'),
 ('medical',60000,160000,70000,400000,690000,96000,'Jaipur 2026 itemized retail CAPEX estimate (200 sq ft; deposit 3x rent)'),
 ('mobile',45000,100000,40000,300000,485000,62000,'Jaipur 2026 itemized retail CAPEX estimate (150 sq ft; deposit 3x rent)'),
 ('cloud',30000,120000,150000,60000,360000,108000,'Jaipur 2026 itemized retail CAPEX estimate (200 sq ft; deposit 3x rent)'),
 ('stationery',30000,80000,90000,80000,280000,48000,'Jaipur 2026 itemized retail CAPEX estimate (200 sq ft; deposit 3x rent)'),
 ('clothing',66000,280000,40000,350000,736000,104000,'Jaipur 2026 itemized retail CAPEX estimate (350 sq ft; deposit 3x rent)');
-- Other cities and localities fall back to MARKET_DATA + COST_DATA (or frontend demo data if offline).

CREATE TABLE IF NOT EXISTS SHOP_LISTINGS (
  ID STRING NOT NULL,
  CITY STRING NOT NULL,
  LOCALITY STRING NOT NULL,
  LISTING_TYPE STRING NOT NULL,
  TITLE STRING NOT NULL,
  AREA_SQFT NUMBER DEFAULT 0,
  PRICE_INR NUMBER NOT NULL,
  DEPOSIT_INR NUMBER DEFAULT 0,
  ADDRESS STRING DEFAULT '',
  DESCRIPTION STRING DEFAULT '',
  CONTACT_PHONE STRING NOT NULL,
  OWNER_NAME STRING DEFAULT '',
  PHOTO_DATA STRING DEFAULT '',
  SOURCE_TAG STRING DEFAULT 'OWNER_LISTED',
  IS_ACTIVE BOOLEAN DEFAULT TRUE,
  CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
  PRIMARY KEY (ID)
);
