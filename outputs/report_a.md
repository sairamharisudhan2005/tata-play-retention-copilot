### Raw audit
Subscribers: (2415, 17); recharges: (13055, 6).

| column | dtype | missing | missing_pct |
| --- | --- | --- | --- |
| subscriber_id | str | 0 | 0.0 |
| city | str | 0 | 0.0 |
| plan_id | str | 0 | 0.0 |
| tenure_months | int64 | 0 | 0.0 |
| age | float64 | 99 | 4.1 |
| payment_mode | str | 116 | 4.8 |
| auto_renew | str | 0 | 0.0 |
| add_on_count | int64 | 0 | 0.0 |
| monthly_recharge_inr | int64 | 0 | 0.0 |
| hours_watched_per_week | float64 | 0 | 0.0 |
| hd_hours_per_week | float64 | 0 | 0.0 |
| sports_hours_per_week | float64 | 0 | 0.0 |
| channels_watched | int64 | 0 | 0.0 |
| support_calls_90d | int64 | 0 | 0.0 |
| closure_request_logged | str | 0 | 0.0 |
| next_cycle_recharge_inr | float64 | 516 | 21.37 |
| churned | int64 | 0 | 0.0 |

| column | dtype | missing | missing_pct |
| --- | --- | --- | --- |
| recharge_id | str | 0 | 0.0 |
| subscriber_id | str | 0 | 0.0 |
| recharge_date | str | 0 | 0.0 |
| amount_inr | str | 0 | 0.0 |
| status | str | 0 | 0.0 |
| channel | str | 0 | 0.0 |

Subscriber duplicates: 15; distinct IDs: 2400; impossible ages: 6; raw city spellings: 22; raw auto-renew spellings: 6.

Recharge duplicates: 60; distinct IDs: 12995; nonnumeric amounts: 366; status spellings: 6; orphans: 10.

### Cleaning
Removed 15 subscriber duplicates, 60 recharge duplicates and 10 orphan recharges. Standardised 892 cities, 695 auto-renew values, and 5099 statuses; converted 6 impossible ages to missing; rebuilt 364 amounts using subscriber monthly charge; parsed 12985 dates. No missing subscriber value was imputed: training-only imputation prevents test leakage.

Clean rows: 2400 subscribers, 12985 recharges; missing age: 104; missing payment: 114; churn: 514 (21.42%); successful revenue: INR 6,457,573.

| city | count |
| --- | --- |
| Mumbai | 524 |
| Delhi | 436 |
| Chennai | 391 |
| Bengaluru | 386 |
| Hyderabad | 262 |
| Pune | 245 |
| Kolkata | 156 |

| auto_renew | count |
| --- | --- |
| No | 1355 |
| Yes | 1045 |

| status | count |
| --- | --- |
| success | 11442 |
| failed | 1422 |
| pending | 121 |

### SQL results
Q1 revenue by plan

| plan_name | revenue | average | subscribers |
| --- | --- | --- | --- |
| Premium | 1471199 | 860.35 | 339 |
| Standard | 1323622 | 492.6 | 559 |
| Standard HD | 1283471 | 645.61 | 407 |
| Premium Plus | 1262398 | 1075.3 | 228 |
| Basic | 782554 | 326.61 | 493 |
| Basic Lite | 334329 | 224.83 | 298 |

Pandas Premium check: sum 1,471,199, average 860.35.

Q2: 76 never successfully recharged; 68 have zero tenure. An inner join only retains matched successful recharges. It would hide subscribers without any such record.

Q3: rank-one counts

| city | count |
| --- | --- |
| Bengaluru | 10 |
| Chennai | 10 |
| Delhi | 5 |
| Hyderabad | 5 |
| Kolkata | 2 |
| Mumbai | 6 |
| Pune | 4 |

| city | subscriber_id | total | rank | dense_rank | row_number |
| --- | --- | --- | --- | --- | --- |
| Kolkata | TP00074 | 6876 | 1 | 1 | 1 |
| Kolkata | TP00917 | 6876 | 1 | 1 | 2 |
| Kolkata | TP00143 | 6582 | 3 | 2 | 3 |
| Kolkata | TP01355 | 6582 | 3 | 2 | 4 |

Use RANK to keep all tied top spenders; ROW_NUMBER arbitrarily drops ties, while DENSE_RANK gives the same rank-one list but differs for later ranks. ROW_NUMBER=1 has exactly one row per city.

Q4: running total

| recharge_id | recharge_date | amount_inr | running_total |
| --- | --- | --- | --- |
| R000053 | 2025-10-15 00:00:00 | 498 | 498 |
| R000055 | 2025-12-15 00:00:00 | 498 | 996 |
| R000056 | 2026-01-15 00:00:00 | 498 | 1494 |
| R000057 | 2026-02-15 00:00:00 | 498 | 1992 |
| R000058 | 2026-03-13 00:00:00 | 498 | 2490 |
