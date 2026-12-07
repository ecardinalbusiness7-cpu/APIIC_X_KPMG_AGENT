# APIIC Water Source & Infrastructure Planning Summary (2027 BAU)

> **Decision-support output only. Approval rests with authorised APIIC officials. Data shown is MOCK/ILLUSTRATIVE.**

## 1. Executive Totals
- **Total Demand:** 168.0 MLD | **Supplied:** 168.0 MLD | **Unmet Gap:** 0.0 MLD
- **Estimated CAPEX:** ₹552.8 Cr | **Annual OPEX:** ₹149.0 Cr/yr
- **Projected Revenue:** ₹355.62 Cr/yr | **Cost Recovery Ratio:** 2.39x
- **Preferred Scenario:** Centralised CETP with STP reuse (Sri City, Naidupeta only) ranks #1 with a score of 73.93/100, balancing ₹815.0 Cr CAPEX, ₹69.0 Cr/yr OPEX, and ₹98.0 Cr/yr net revenue (break-even: 8-9 yrs).

## 2. Data Quality Report
Total flagged items: **5** (High severity: 3)

| Dataset | Record | Severity | Issue | Confirm With |
|---|---|---|---|---|
| estates.csv | EST_DONAKONDA | HIGH | Missing coordinates for Donakonda (lat=15.838, lon=nan) | APIIC GIS (AGILE 2.0) |
| demand.csv | EST_DONAKONDA (2026 rapid_growth) | HIGH | Unusual demand value: -5.0 MLD (expected 0.0-500.0 MLD) | APIIC Engineering Department |
| sources.csv | SRC_TANKER_TEMP | MEDIUM | Source 'Emergency Municipal Tanker Supply' has available_MLD = 0.0 | Water Resources Dept / Municipal Authority |
| tariffs.csv | emergency_typo | HIGH | Tariff ₹600.0/kL outside plausible range (₹5.0-₹250.0/kL) | APIIC Finance & Tariff Cell |
| routes.csv | 14 route pairs | LOW | 14 route(s) missing distance_km (e.g., SRC_KANDALERU -> EST_DONAKONDA) | APIIC Engineering / GIS |

## 3. Estate-wise Summary
| Estate | District | Demand (MLD) | Supplied (MLD) | Gap (MLD) | CAPEX (₹ Cr) | OPEX (₹ Cr/yr) | Revenue (₹ Cr/yr) |
|---|---|---|---|---|---|---|---|
| Sri City | Tirupati | 44.0 | 44.0 | 0.0 | 261.0 | 32.0 | 98.11 |
| Orvakal | Kurnool | 42.0 | 42.0 | 0.0 | 72.8 | 39.6 | 83.99 |
| Kopparthy | YSR Kadapa | 46.0 | 46.0 | 0.0 | 39.2 | 46.4 | 101.61 |
| Naidupeta | Tirupati | 21.0 | 21.0 | 0.0 | 179.8 | 17.7 | 45.63 |
| Hindupur | Sri Sathya Sai | 15.0 | 15.0 | 0.0 | 0.0 | 13.3 | 26.28 |

## 4. Scenario Ranking
| Rank | Scenario | CAPEX (₹ Cr) | OPEX (₹ Cr/yr) | Net Rev (₹ Cr/yr) | Break-even | Score |
|---|---|---|---|---|---|---|
| 1 | Centralised CETP with STP reuse (Sri City, Naidupeta only) | 815.0 | 69.0 | 98.0 | 8-9 yrs | 73.93 |
| 2 | Desalination 50 MLD (coastal cluster) | 799.0 | 165.0 | 180.0 | 9-10 yrs | 72.25 |
| 3 | Current arrangement (100% reservoir water) | 0.0 | 82.0 | 213.0 | n.a. | 67.51 |
| 4 | Municipal STP reuse | 553.0 | 149.0 | 226.0 | 8-10 yrs | 66.58 |
| 5 | Decentralised CETP with STP reuse | 1311.0 | 208.0 | 229.0 | 7-9 yrs | 57.43 |
| 6 | Decentralised CETP at each estate | 758.0 | 206.0 | 222.0 | 7-9 yrs | 53.11 |
| 7 | Desalination 15 MLD (standalone) | 285.0 | 72.0 | 35.0 | unviable | 42.89 |