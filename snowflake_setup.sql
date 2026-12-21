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
 ('Vaishali Nagar','Jaipur','clothing',28,1750,42,65000,35000,14000,1250000,'seasonal','Amrapali Marg & Queens Rd form West Jaipur premier boutique hub; curated ethnic/Indo-western wear wins.','Perplexity research (Housing.com/MagicBricks rent + Tier-2 benchmarks)','2026-12-21'),
 ('Malviya Nagar','Jaipur','cafe',99,220,62,55000,43000,22000,1200000,'growing','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','kirana',198,170,14,33000,24000,12000,600000,'stable','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','salon',20,550,65,55000,49500,18000,900000,'stable','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','medical',77,330,20,55000,31000,14000,1100000,'stable','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','mobile',28,1500,24,55000,28500,13000,1000000,'seasonal','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','cloud',61,280,60,19000,57000,30000,700000,'growing','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','stationery',66,140,35,38000,12000,9000,450000,'seasonal','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Malviya Nagar','Jaipur','clothing',33,1100,40,55000,28500,15000,1500000,'seasonal','Malviya Nagar: Gaurav Tower, Jawahar Circle and Tonk Road/Mansarovar link drive student and family footfall, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','cafe',90,285,62,85000,43000,25500,1380000,'growing','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','kirana',180,220,14,51000,24000,14000,690000,'stable','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','salon',18,715,65,85000,49500,20500,1030000,'stable','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','medical',70,430,20,85000,31000,16000,1260000,'stable','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','mobile',25,1950,24,85000,28500,15000,1150000,'stable','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','cloud',55,365,60,30000,57000,34500,800000,'growing','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','stationery',60,180,35,59000,12000,10500,520000,'seasonal','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('C-Scheme','Jaipur','clothing',30,1430,40,85000,28500,17000,1720000,'seasonal','C-Scheme: Ashok Marg, Bhawani Singh Road and Collectorate-area offices give high-spend weekday and evening traffic, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','cafe',90,210,62,35000,39000,22000,1200000,'growing','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','kirana',180,160,14,21000,22000,12000,600000,'stable','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','salon',18,520,65,35000,45000,18000,900000,'stable','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','medical',70,315,20,35000,28000,14000,1100000,'stable','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','mobile',25,1425,24,35000,26000,13000,1000000,'seasonal','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','cloud',55,265,60,12000,52000,30000,700000,'growing','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','stationery',60,135,35,24000,11000,9000,450000,'seasonal','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jagatpura','Jaipur','clothing',30,1045,40,35000,26000,15000,1500000,'seasonal','Jagatpura: Jagatpura Road, Mahal Road and Gopalpura Bypass link new apartment clusters and coaching/IT hostel demand, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','cafe',112,200,62,60000,39000,22000,1200000,'growing','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','kirana',225,155,14,36000,22000,12000,600000,'stable','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','salon',22,495,65,60000,45000,18000,900000,'stable','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','medical',88,295,20,60000,28000,14000,1100000,'stable','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','mobile',31,1350,24,60000,26000,13000,1000000,'stable','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','cloud',69,250,60,21000,52000,30000,700000,'growing','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','stationery',75,125,35,42000,11000,9000,450000,'seasonal','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Raja Park','Jaipur','clothing',38,990,40,60000,26000,15000,1500000,'seasonal','Raja Park: Raja Park Main Market and Tilak Marg draw dense shopper and wedding-season traffic, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','cafe',90,175,62,25000,39000,22000,1200000,'growing','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','kirana',180,135,14,15000,22000,12000,600000,'stable','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','salon',18,440,65,25000,45000,18000,900000,'stable','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','medical',70,265,20,25000,28000,14000,1100000,'stable','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','mobile',25,1200,24,25000,26000,13000,1000000,'seasonal','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','cloud',55,225,60,9000,52000,30000,700000,'growing','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','stationery',60,110,35,18000,11000,9000,450000,'seasonal','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Jhotwara','Jaipur','clothing',30,880,40,25000,26000,15000,1500000,'seasonal','Jhotwara: Jhotwara Road, Kalwar Road and Jhotwara Industrial Area serve price-sensitive working-class households, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','cafe',90,200,62,32000,39000,22000,1200000,'growing','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','kirana',180,155,14,19000,22000,12000,600000,'stable','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','salon',18,495,65,32000,45000,18000,900000,'stable','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','medical',70,295,20,32000,28000,14000,1100000,'stable','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','mobile',25,1350,24,32000,26000,13000,1000000,'seasonal','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','cloud',55,250,60,11000,52000,30000,700000,'growing','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','stationery',60,125,35,22000,11000,9000,450000,'seasonal','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Vidhyadhar Nagar','Jaipur','clothing',30,990,40,32000,26000,15000,1500000,'seasonal','Vidhyadhar Nagar: Sikar Road, Vidhyadhar Nagar Stadium area and Sector 5 Road serve planned-colony families, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','cafe',81,210,62,30000,39000,22000,1200000,'growing','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes cafe demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','kirana',162,160,14,18000,22000,12000,600000,'stable','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes kirana demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','salon',16,520,65,30000,45000,18000,900000,'stable','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes salon demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','medical',63,315,20,30000,28000,14000,1100000,'stable','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes medical demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','mobile',22,1425,24,30000,26000,13000,1000000,'seasonal','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes mobile demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','cloud',50,265,60,10000,52000,30000,700000,'growing','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes cloud demand (basement unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','stationery',54,135,35,21000,11000,9000,450000,'seasonal','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes stationery demand (lane unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Sitapura','Jaipur','clothing',27,1045,40,30000,26000,15000,1500000,'seasonal','Sitapura: Tonk Road, Sitapura Industrial Area and JECC give B2B/worker lunch and gem-jewellery staff demand, which shapes clothing demand (main unit, ~300 sq ft).','Perplexity 2026 Jaipur benchmark (portal rent bands + Rajasthan min-wage; gross-margin aligned)','2026-12-21'),
 ('Bapu Nagar','Jaipur','cafe',88,210,62,28000,42000,19000,600000,'growing','Steady evening footfall from Rajasthan University students, Lal Kothi coaching attendees, and young professionals along JLN Marg and University Marg drives strong quick-bite and specialty coffee velocity.','99acres & MagicBricks Bapu Nagar 2026 commercial listings (~₹33-₹68/sq ft) + Rajasthan 2026 market wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','kirana',130,320,15,20000,24000,10000,460000,'stable','Established bungalow households in Bapu Nagar sectors and adjacent PG lanes near Gandhi Nagar Railway Station sustain consistent daily dairy, snack, and grocery top-up orders.','MagicBricks & 99acres Bapu Nagar 2026 listings + Rajasthan 2026 retail wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','salon',16,580,66,25000,48000,16500,540000,'growing','Mix of affluent residents near JLN Marg and college youth along University Marg supports recurring grooming, hair-color, and skin-care bookings.','MagicBricks Bapu Nagar 2026 listings + Rajasthan 2026 market wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','medical',92,430,20,26000,34000,12500,620000,'stable','Proximity to SMS Hospital corridor, Santokba Durlabhji Memorial Hospital (SDMH), and local diagnostic clinics anchors steady prescription and chronic-care sales.','99acres & MagicBricks Bapu Nagar 2026 listings + Rajasthan 2026 market wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','mobile',26,880,24,26000,28000,11000,560000,'stable','Dense coaching and university student traffic crossing Gandhi Nagar Mode and Tonk Phatak drives reliable demand for express screen repairs, chargers, and budget accessories.','MagicBricks Bapu Nagar 2026 listings + Rajasthan 2026 market wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','cloud',70,250,60,15000,40000,17500,390000,'growing','Upper-basement and lane kitchens in Bapu Nagar and Lal Kothi (listed ~₹10k-₹18k/mo on MagicBricks) serve dense PG, hostel, and late-night university delivery orders.','MagicBricks Bapu Nagar upper-basement 2026 listings (₹10k-₹18k/mo) + Rajasthan 2026 wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','stationery',95,170,36,19000,22000,9500,350000,'seasonal','Rajasthan University, Poddar College, and nearby Lal Kothi / Tonk Phatak coaching centers create high-volume spiral-binding, exam-note, and project-printing demand.','MagicBricks & 99acres Bapu Nagar 2026 listings + Rajasthan 2026 market wage benchmarks','2026-12-21'),
 ('Bapu Nagar','Jaipur','clothing',20,1100,40,28000,30000,12500,600000,'seasonal','Boutiques and casualwear shops along Tonk Road frontage and near University Marg attract college shoppers for everyday western wear and residential festive ethnic purchases.','99acres & MagicBricks Bapu Nagar 2026 listings + Rajasthan 2026 market wage benchmarks','2026-12-21'),
 ('Tonk Road','Jaipur','cafe',120,230,62,42000,40000,32000,1200000,'growing','Office workers and families near Gandhi Nagar Mod, Jawahar Circle side links, Lal Kothi and Durgapura give steady lunch, evening and weekend cafe traffic along Tonk Road.','Modelled estimate. Rent is anchored to 2026 Tonk Road listings: Housing.com shops at ₹18k–₹50k a month, a 700 sq ft showroom at ₹45k, and MagicBricks and OLX Lal Kothi and Durgapura units. Wages are Rajasthan market hiring rates, above the ₹7,410–₹9,334 minimum-wage floor.','2026-12-21'),
 ('Tonk Road','Jaipur','kirana',200,185,15,18000,23000,12000,650000,'stable','Dense flats and builder floors in Durgapura, Mahaveer Nagar and Lal Kothi lanes off Tonk Road keep daily-needs demand steady.','Modelled estimate. Lane rent follows the lower-end Housing.com Tonk Road shop listings (₹18k–₹25k) rather than main-road frontage. Wages are about ₹11–12k per helper.','2026-12-21'),
 ('Tonk Road','Jaipur','salon',22,480,66,38000,48000,19000,950000,'stable','Working professionals and families around Gandhi Nagar Mod, Lal Kothi and Durgapura support steady unisex salon visits, with stronger bookings before weddings and festivals.','Modelled estimate. Rent is based on a ground-floor main-road unit at about 300 sq ft in the Housing.com and MagicBricks Tonk Road range. Wages run ₹14–18k per stylist.','2026-12-21'),
 ('Tonk Road','Jaipur','medical',85,340,20,40000,30000,14000,1150000,'stable','Clinics and hospitals clustered along Tonk Road near Lal Kothi, Durgapura and the Gandhi Nagar Mod stretch generate steady prescription demand.','Modelled estimate. Rent is anchored to main-road shop listings, with a ₹50k Tonk Road Housing.com shop at the top of the range. Staff cost includes a registered pharmacist.','2026-12-21'),
 ('Tonk Road','Jaipur','mobile',28,1800,24,40000,28000,14000,1050000,'seasonal','Students from the Bapu Nagar and Lal Kothi side and commuters through Gandhi Nagar Mod and Durgapura buy accessories and repairs all year, with handset sales peaking at Diwali.','Modelled estimate. The ticket is blended across accessories, repairs and handsets, with a gross margin of about 24%. Rent is anchored to Tonk Road main-road shop listings.','2026-12-21'),
 ('Tonk Road','Jaipur','cloud',65,290,60,12000,45000,34000,700000,'growing','A back-lane or basement kitchen in Durgapura or Lal Kothi can reach PG, office and apartment orders along Tonk Road and the Gandhi Nagar Mod belt within a short delivery radius.','Modelled estimate. The 60% margin is gross, before aggregator commission, which sits in other_monthly_inr with packaging, gas and power. Rent is for a basement or back-lane unit, set at about 30% of the main-road band, and is not taken from a specific listing.','2026-12-21'),
 ('Tonk Road','Jaipur','stationery',55,140,36,20000,12000,9000,450000,'seasonal','School and college demand from Lal Kothi, Durgapura and the nearby Bapu Nagar institute belt peaks in the April–July admission season and before exams.','Modelled estimate. Rent is for a lane or secondary-road unit, anchored to the lower-end Tonk Road shop listings (₹18k–₹25k).','2026-12-21'),
 ('Tonk Road','Jaipur','clothing',30,1100,40,45000,28000,16000,1500000,'seasonal','Family and festive shoppers along Tonk Road between Durgapura and Gandhi Nagar Mod spend most in the wedding and Diwali seasons, while the Raja Park and MI Road markets draw away big-ticket buying.','Modelled estimate. Rent is anchored to main-road frontage on Tonk Road, between the ₹45k 700 sq ft showroom listing and the ₹50k shop listing. Wages are about ₹13–15k per salesperson.','2026-12-21'),
 ('Civil Lines','Jaipur','cafe',100,300,62,38000,40000,30000,1300000,'stable','Affluent bungalow residents, office staff and Civil Lines Metro commuters on Ajmer Road, Hawa Sadak and Jacob Road support a premium, higher-ticket cafe trade.','Modelled estimate. Rent is anchored to a Civil Lines shop at ₹38,000 (OLX, 28 Oct 2026) and 99acres Civil Lines listings. Housing.com lists smaller Civil Lines shops at ₹8,000–₹12,000. Wages are Rajasthan market hiring rates, above the ₹7,410–₹9,334 minimum-wage floor.','2026-12-21'),
 ('Civil Lines','Jaipur','kirana',130,260,15,12000,23000,11000,700000,'stable','Households in the Keshav Nagar and Jai Ambey Colony lanes and the bungalow areas off Jacob Road and Ajmer Road buy daily needs in larger baskets, often by phone or delivery.','Modelled estimate. Lane rent follows Housing.com Civil Lines shop listings at ₹8,000 for 200 sq ft in Jai Ambey Colony and ₹12,000 for 250 sq ft in Keshav Nagar. Wages are about ₹11–12k per helper.','2026-12-21'),
 ('Civil Lines','Jaipur','salon',20,650,66,36000,50000,20000,1100000,'stable','Higher-income clients from the bungalows around Hawa Sadak, Jacob Road and nearby C-Scheme pay for premium grooming and bridal services.','Modelled estimate. Rent is for a ground-floor unit of about 300 sq ft, at about 95% of the ₹38k Civil Lines main-road anchor. Wages are ₹15–19k per stylist.','2026-12-21'),
 ('Civil Lines','Jaipur','medical',80,380,20,38000,30000,14000,1100000,'stable','Clinics, senior residents and older households along Ajmer Road, Hawa Sadak and Jacob Road produce steady, higher-value prescription demand.','Modelled estimate. Rent is anchored to the ₹38k Civil Lines main-road shop. Staff cost includes a registered pharmacist.','2026-12-21'),
 ('Civil Lines','Jaipur','mobile',22,2200,24,36000,26000,13000,1000000,'seasonal','Affluent buyers around Ajmer Road, Hawa Sadak and the Civil Lines Metro station favour premium handsets and accessories, with peaks at Diwali and launch seasons.','Modelled estimate. The ticket is blended across accessories, repairs and handsets, with a gross margin of about 24%. Rent is anchored to Civil Lines main-road shop listings.','2026-12-21'),
 ('Civil Lines','Jaipur','cloud',65,340,60,9000,44000,34000,700000,'growing','A back-lane kitchen in Keshav Nagar or Jai Ambey Colony can deliver to bungalow and apartment households around Jacob Road, Hawa Sadak and Ajmer Road.','Modelled estimate. The 60% margin is gross, before aggregator commission, which sits in other_monthly_inr with packaging, gas and power. Rent is for a back-lane or basement unit, set at about the ₹8k Jai Ambey Colony lane listing.','2026-12-21'),
 ('Civil Lines','Jaipur','stationery',50,160,36,14000,12000,8000,450000,'seasonal','Nearby schools, offices and government establishments along Ajmer Road, Jacob Road and Hawa Sadak buy stationery year-round, with peaks in the April–July school season.','Modelled estimate. Rent is for a lane or secondary-road unit, anchored to the ₹8k–₹12k Housing.com Civil Lines lane shop listings.','2026-12-21'),
 ('Civil Lines','Jaipur','clothing',22,1700,40,38000,28000,16000,1600000,'seasonal','Boutique and premium-wear shoppers from the bungalow belt along Hawa Sadak, Jacob Road and Ajmer Road spend most in wedding and festive seasons, though bigger spends often go to C-Scheme and MI Road.','Modelled estimate. Rent is anchored to the ₹38k Civil Lines main-road shop. The 99acres listing for a 275 sq ft ground-floor shop in Geetanjali Towers gives a comparable frontage size. Wages are about ₹13–16k per salesperson.','2026-12-21');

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
 ('Vaishali Nagar','Jaipur','clothing',85,'Perplexity market estimate (2 km Vaishali Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','cafe',14,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','kirana',24,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','salon',18,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','medical',17,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','mobile',12,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','cloud',11,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','stationery',14,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('Malviya Nagar','Jaipur','clothing',22,'Perplexity 2026 market estimate (2 km Malviya Nagar radius; verify with OSM)'),
 ('C-Scheme','Jaipur','cafe',13,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','kirana',22,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','salon',16,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','medical',15,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','mobile',11,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','cloud',10,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','stationery',13,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('C-Scheme','Jaipur','clothing',20,'Perplexity 2026 market estimate (2 km C-Scheme radius; verify with OSM)'),
 ('Jagatpura','Jaipur','cafe',12,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','kirana',20,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','salon',15,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','medical',14,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','mobile',10,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','cloud',9,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','stationery',12,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Jagatpura','Jaipur','clothing',18,'Perplexity 2026 market estimate (2 km Jagatpura radius; verify with OSM)'),
 ('Raja Park','Jaipur','cafe',17,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','kirana',28,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','salon',21,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','medical',20,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','mobile',14,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','cloud',13,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','stationery',17,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Raja Park','Jaipur','clothing',25,'Perplexity 2026 market estimate (2 km Raja Park radius; verify with OSM)'),
 ('Jhotwara','Jaipur','cafe',11,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','kirana',18,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','salon',14,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','medical',13,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','mobile',9,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','cloud',8,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','stationery',11,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Jhotwara','Jaipur','clothing',16,'Perplexity 2026 market estimate (2 km Jhotwara radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','cafe',12,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','kirana',20,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','salon',15,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','medical',14,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','mobile',10,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','cloud',9,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','stationery',12,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Vidhyadhar Nagar','Jaipur','clothing',18,'Perplexity 2026 market estimate (2 km Vidhyadhar Nagar radius; verify with OSM)'),
 ('Sitapura','Jaipur','cafe',10,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','kirana',16,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','salon',12,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','medical',11,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','mobile',8,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','cloud',7,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','stationery',10,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Sitapura','Jaipur','clothing',14,'Perplexity 2026 market estimate (2 km Sitapura radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','cafe',46,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','kirana',58,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','salon',38,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','medical',52,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','mobile',44,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','cloud',48,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','stationery',36,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Bapu Nagar','Jaipur','clothing',50,'Perplexity 2026 market estimate (2 km Bapu Nagar radius; verify with OSM)'),
 ('Tonk Road','Jaipur','cafe',18,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','kirana',24,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','salon',18,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','medical',17,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','mobile',13,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','cloud',11,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','stationery',13,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Tonk Road','Jaipur','clothing',20,'Perplexity 2026 market estimate (2 km Tonk Road radius; verify with OSM)'),
 ('Civil Lines','Jaipur','cafe',14,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','kirana',18,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','salon',18,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','medical',16,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','mobile',10,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','cloud',10,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','stationery',10,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)'),
 ('Civil Lines','Jaipur','clothing',16,'Perplexity 2026 market estimate (2 km Civil Lines radius; verify with OSM)');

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

-- Provenance & data-status metadata columns expected by main.py /analyze
ALTER TABLE MARKET_DATA ADD COLUMN IF NOT EXISTS DATA_STATUS STRING;
UPDATE MARKET_DATA SET DATA_STATUS = COALESCE(DATA_STATUS, 'ESTIMATE');
ALTER TABLE LOCALITY_DATA ADD COLUMN IF NOT EXISTS DATA_STATUS STRING;
UPDATE LOCALITY_DATA SET DATA_STATUS = COALESCE(DATA_STATUS, 'ESTIMATE');
ALTER TABLE COST_DATA ADD COLUMN IF NOT EXISTS SOURCE STRING;
UPDATE COST_DATA SET SOURCE = COALESCE(SOURCE, 'curated demo');
ALTER TABLE COST_DATA ADD COLUMN IF NOT EXISTS UPDATED_ON DATE;
UPDATE COST_DATA SET UPDATED_ON = COALESCE(UPDATED_ON, '2026-12-01');
ALTER TABLE COST_DATA ADD COLUMN IF NOT EXISTS DATA_STATUS STRING;
UPDATE COST_DATA SET DATA_STATUS = COALESCE(DATA_STATUS, 'ESTIMATE');
ALTER TABLE COMPETITORS ADD COLUMN IF NOT EXISTS UPDATED_ON DATE;
UPDATE COMPETITORS SET UPDATED_ON = COALESCE(UPDATED_ON, '2026-12-21');
ALTER TABLE COMPETITORS ADD COLUMN IF NOT EXISTS DATA_STATUS STRING;
UPDATE COMPETITORS SET DATA_STATUS = COALESCE(DATA_STATUS, 'ESTIMATE');
ALTER TABLE NICHE_DYNAMICS ADD COLUMN IF NOT EXISTS UPDATED_ON DATE;
UPDATE NICHE_DYNAMICS SET UPDATED_ON = COALESCE(UPDATED_ON, '2026-12-21');
ALTER TABLE NICHE_DYNAMICS ADD COLUMN IF NOT EXISTS DATA_STATUS STRING;
UPDATE NICHE_DYNAMICS SET DATA_STATUS = COALESCE(DATA_STATUS, 'ESTIMATE');
ALTER TABLE CAPEX_BREAKDOWN ADD COLUMN IF NOT EXISTS UPDATED_ON DATE;
UPDATE CAPEX_BREAKDOWN SET UPDATED_ON = COALESCE(UPDATED_ON, '2026-12-21');
ALTER TABLE CAPEX_BREAKDOWN ADD COLUMN IF NOT EXISTS DATA_STATUS STRING;
UPDATE CAPEX_BREAKDOWN SET DATA_STATUS = COALESCE(DATA_STATUS, 'ESTIMATE');

CREATE TABLE IF NOT EXISTS ACTUAL_OBSERVATIONS (
  ID STRING DEFAULT UUID_STRING(),
  CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  CITY STRING, NICHE STRING, PERIOD_MONTH DATE, DAYS_PER_MONTH NUMBER,
  EST_CUSTOMERS_PER_DAY FLOAT, ACTUAL_CUSTOMERS_PER_DAY FLOAT,
  EST_AVG_TICKET FLOAT, ACTUAL_AVG_TICKET FLOAT,
  EST_MARGIN_PCT FLOAT, ACTUAL_MARGIN_PCT FLOAT,
  EST_RENT FLOAT, ACTUAL_RENT FLOAT,
  EST_STAFF_COST FLOAT, ACTUAL_STAFF_COST FLOAT,
  EST_OTHER_MONTHLY FLOAT, ACTUAL_OTHER_MONTHLY FLOAT,
  ACTUAL_MONTHLY_SALES FLOAT, EST_MONTHLY_NET FLOAT, ACTUAL_MONTHLY_NET FLOAT,
  CONSENT_GIVEN BOOLEAN, CONSENT_TEXT_VERSION STRING,
  SOURCE STRING, DATA_STATUS STRING
);
-- Other cities and localities fall back to MARKET_DATA + COST_DATA (or frontend demo data if offline).
