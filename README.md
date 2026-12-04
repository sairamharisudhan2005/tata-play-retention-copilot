# Tata Play Subscriber Retention & Support Copilot

## Overview

A fictional, synthetic-data capstone. The pipeline cleans subscriber records, predicts April 2026 churn using information available by March 31, segments accounts, estimates revenue at risk and uses an offline mock model for ticket handling and grounded retention briefs. No real Tata Play policy, pricing or subscriber data is used.

## Reproduce

Use Python 3.11 or 3.12. Run these commands from the repository root in order (Windows PowerShell; on macOS/Linux activate with `source .venv/bin/activate`). The ONNX embedding model requires a one-time download.

1. `python -m venv .venv`

2. `.\.venv\Scripts\Activate.ps1`

3. `python -m pip install -r requirements.txt`

4. `python generate_data.py`

5. `python part_a.py`

6. `python part_b.py`

7. `python part_c.py`

8. `python tickets.py`

9. `python policy_retrieval.py`

10. `python copilot.py`

11. `python build_readme.py`

12. `python -m pip freeze > requirements.txt`

The provided pins are from the assignment. Record the actual environment after reproducing; do not treat reference numbers as measured results.

README assembly environment: Python 3.12.0; pandas 3.1.1, numpy 2.4.6, scikit-learn 1.9.1, joblib 1.6.0, pydantic 2.14.4, langchain-core 1.8.4, chromadb 1.5.9.

## Part A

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

## Part B

### Framing

| Question | Answer |
| --- | --- |
| Decision | Flag subscribers for retention before April |
| Who acts | Retention desk prioritises outbound offers |
| Target | churned |
| Type | Binary category: 0 stays, 1 leaves |
| Costs | INR 1,200 per missed churner; INR 300 per needless offer |

Churn: 514 of 2400 (21.42%); missing recency: 76.

| Set | Rows | Churners |
| --- | --- | --- |
| train | 1440 | 308 |
| validation | 480 | 103 |
| test | 480 | 103 |

Training fits parameters and cross-validation selects hyperparameters; validation selects the alert threshold and model; test is used only after these choices are frozen.

### Leakage experiment

| experiment | accuracy | f1 |
| --- | --- | --- |
| with leakage | 0.983 | 0.961 |
| without leakage | 0.823 | 0.514 |

The closure request is logged in April and next-cycle recharge is known only afterward. Neither is available on March 31, so the apparently excellent leaky model cannot be deployed. Subscriber ID and target are also not features.

### Preprocessing

Output columns: 31; train median age: 38.0; train scaler mean tenure: 22.65; full-data tenure mean: 22.46. The sample mean differs because training excludes validation and test. No missing transformed values remain.

### Baseline and overfitting

| model | train_accuracy | accuracy | precision | recall | f1 |
| --- | --- | --- | --- | --- | --- |
| majority | 0.786 | 0.785 | 0.0 | 0.0 | 0.0 |
| logistic | 0.833 | 0.833 | 0.646 | 0.495 | 0.56 |
| tree | 1.0 | 0.75 | 0.429 | 0.495 | 0.459 |
| forest | 1.0 | 0.823 | 0.625 | 0.437 | 0.514 |

| depth | train_accuracy | val_f1 |
| --- | --- | --- |
| 1 | 0.815 | 0.434 |
| 2 | 0.832 | 0.413 |
| 3 | 0.839 | 0.408 |
| 4 | 0.844 | 0.422 |
| 5 | 0.862 | 0.529 |
| 6 | 0.883 | 0.545 |
| 7 | 0.908 | 0.488 |
| 8 | 0.924 | 0.489 |
| 9 | 0.944 | 0.468 |
| 10 | 0.957 | 0.44 |

Increasing depth lets the greedy tree memorise increasingly small training groups. The widening train-validation gap indicates overfitting rather than better generalisation.

### Cross-validation

| model | combinations | fits | best_params | mean_f1 | std_f1 |
| --- | --- | --- | --- | --- | --- |
| logistic | 5 | 25 | {'model__C': 100} | 0.507 | 0.035 |
| forest | 45 | 225 | {'model__max_depth': 8, 'model__max_features': 5, 'model__n_estimators': 100} | 0.439 | 0.061 |

logistic has the smaller cross-fold standard deviation, indicating more consistent performance across training samples. The forest uses 45 combinations and 225 fold fits (plus final refit).

### Validation cost sweep

| model | threshold | FP | FN | cost |
| --- | --- | --- | --- | --- |
| logistic | 0.1 | 178 | 10 | 65400 |
| logistic | 0.15 | 136 | 17 | 61200 |
| logistic | 0.2 | 112 | 19 | 56400 |
| logistic | 0.25 | 90 | 28 | 60600 |
| logistic | 0.3 | 77 | 32 | 61500 |
| logistic | 0.35 | 64 | 36 | 62400 |
| logistic | 0.4 | 49 | 41 | 63900 |
| logistic | 0.45 | 38 | 46 | 66600 |
| logistic | 0.5 | 29 | 53 | 72300 |
| logistic | 0.55 | 23 | 57 | 75300 |
| logistic | 0.6 | 17 | 62 | 79500 |
| logistic | 0.65 | 12 | 64 | 80400 |
| logistic | 0.7 | 10 | 69 | 85800 |
| logistic | 0.75 | 7 | 72 | 88500 |
| logistic | 0.8 | 2 | 76 | 91800 |
| logistic | 0.85 | 0 | 82 | 98400 |
| logistic | 0.9 | 0 | 91 | 109200 |
| forest | 0.1 | 236 | 5 | 76800 |
| forest | 0.15 | 168 | 11 | 63600 |
| forest | 0.2 | 126 | 15 | 55800 |
| forest | 0.25 | 93 | 22 | 54300 |
| forest | 0.3 | 69 | 27 | 53100 |
| forest | 0.35 | 52 | 36 | 58800 |
| forest | 0.4 | 38 | 39 | 58200 |
| forest | 0.45 | 28 | 48 | 66000 |
| forest | 0.5 | 16 | 59 | 75600 |
| forest | 0.55 | 11 | 72 | 89700 |
| forest | 0.6 | 3 | 83 | 100500 |
| forest | 0.65 | 1 | 89 | 107100 |
| forest | 0.7 | 0 | 91 | 109200 |
| forest | 0.75 | 0 | 99 | 118800 |
| forest | 0.8 | 0 | 102 | 122400 |
| forest | 0.85 | 0 | 102 | 122400 |
| forest | 0.9 | 0 | 103 | 123600 |

| model | threshold | accuracy | precision | recall | f1 | TN | FP | FN | TP | cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| logistic | 0.2 | 0.727 | 0.429 | 0.816 | 0.562 | 265 | 112 | 19 | 84 | 56400 |
| forest | 0.3 | 0.8 | 0.524 | 0.738 | 0.613 | 308 | 69 | 27 | 76 | 53100 |

Selected **forest** before testing because its validation cost is lowest. Accuracy alone does not reflect the fourfold cost of a missed churner. Logistic regression coefficients are easier to explain, whereas a forest captures nonlinear interactions. Feature importance helps explain the forest but does not establish causation.

### Test evaluation

| model | threshold | accuracy | precision | recall | f1 | TN | FP | FN | TP | cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| logistic | 0.2 | 0.752 | 0.457 | 0.835 | 0.591 | 275 | 102 | 17 | 86 | 51000 |
| forest | 0.3 | 0.8 | 0.525 | 0.718 | 0.607 | 310 | 67 | 29 | 74 | 54900 |

No action: INR 123,600; offer everyone: INR 113,100; selected cost ratio: 44.42%. All three acceptance bars passed: True.

### Model explanation

| feature | importance |
| --- | --- |
| num__support_calls_90d | 0.1961 |
| num__recency_days | 0.0906 |
| num__tenure_months | 0.0818 |
| num__n_success_6m | 0.0786 |
| num__hd_hours_per_week | 0.0668 |

| feature | coefficient | business reading |
| --- | --- | --- |
| support_calls_90d | 1.0747 | More service calls indicate frustration |
| tenure_months | -0.5112 | Longer relationships can reduce risk |
| n_failed_6m | 0.2111 | Failed payments indicate friction |

Importance measures predictive contribution, not causal effect. Recency reflects missed renewal, tenure reflects relationship maturity and viewing/spend may signal engagement or affordability.

Model reload probabilities identical: True. Saved 480 test scores. No imputer, scaler, encoder or threshold search saw test rows. Order: split → fit and tune on training → choose cost on validation → final test once.

## Part C

### K-means

| K | inertia | silhouette |
| --- | --- | --- |
| 2 | 3728.219 | 0.42 |
| 3 | 2812.958 | 0.346 |
| 4 | 2193.933 | 0.34 |
| 5 | 1781.092 | 0.343 |
| 6 | 1502.476 | 0.344 |
| 7 | 1292.83 | 0.364 |
| 8 | 1191.417 | 0.336 |

Inertia falls as more centroids divide the same points. K=2 has the highest silhouette because it separates broad groups, but it misses differences in tenure and spending. K=4 balances the elbow, comparable silhouette among K=3–5 and actionable business groups.

| segment_id | size | tenure | hours | monthly | churn_rate | name | action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 593 | 23.583 | 7.077 | 301.325 | 0.224 | Budget | Explain affordable plan options |
| 1 | 543 | 34.162 | 22.239 | 559.727 | 0.134 | Established Families | Promote relevant family packs |
| 2 | 480 | 34.202 | 33.639 | 942.323 | 0.106 | Premium | Protect viewing quality and offer relevant premium content |
| 3 | 784 | 6.316 | 14.851 | 513.508 | 0.328 | At-Risk | Proactive onboarding and retention review |

Cluster numbers are arbitrary labels. Churn is used only to describe clusters, not to fit them.

Hand calculation: mean=[22.46, 18.3592, 557.3012], scale=[15.3034, 10.4135, 261.0459], z=(x−mean)/scale=[-1.2063, -0.3226, -0.1429]. Distance is sqrt(sum((z−centroid)^2)).

| segment_id | name | centroid | distance |
| --- | --- | --- | --- |
| 0 | Budget | [0.0734, -1.0834, -0.9806] | 1.7083 |
| 1 | Established Families | [0.7629, 0.3727, 0.0075] | 2.0937 |
| 2 | Premium | [0.7673, 1.4673, 1.4749] | 3.117 |
| 3 | At-Risk | [-1.056, -0.3379, -0.1667] | 0.1529 |

Nearest: At-Risk (3); predict agrees.

### Collinearity

| index | hours_watched_per_week | hd_hours_per_week | sports_hours_per_week | channels_watched |
| --- | --- | --- | --- | --- |
| hours_watched_per_week | 1.0 | 0.979 | 0.947 | 0.938 |
| hd_hours_per_week | 0.979 | 1.0 | 0.927 | 0.921 |
| sports_hours_per_week | 0.947 | 0.927 | 1.0 | 0.891 |
| channels_watched | 0.938 | 0.921 | 0.891 | 1.0 |

| feature A | feature B | correlation |
| --- | --- | --- |
| hours_watched_per_week | hd_hours_per_week | 0.979 |
| hours_watched_per_week | sports_hours_per_week | 0.947 |
| hours_watched_per_week | channels_watched | 0.938 |
| hd_hours_per_week | sports_hours_per_week | 0.927 |
| hd_hours_per_week | channels_watched | 0.921 |

### Spend model

1508 train rows; 378 test rows, all non-churners.

| model | alpha | cv_r2 | test_r2 | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| Linear | none | 0.99411 | 0.993 | 20.15674 | 24.70148 |
| Ridge | 0.01 | 0.99411 | 0.993 | 20.15636 | 24.70103 |
| Lasso | 0.1 | 0.99412 | 0.99303 | 20.11349 | 24.64875 |

| index | coefficient |
| --- | --- |
| monthly_recharge_inr | 269.59999 |
| tenure_months | 0.0 |
| hours_watched_per_week | -0.0 |
| hd_hours_per_week | 30.98026 |
| sports_hours_per_week | 23.86719 |
| channels_watched | 0.0 |
| support_calls_90d | -0.93093 |

Exactly zero coefficients: tenure_months, hours_watched_per_week, channels_watched. Lasso penalises absolute coefficient size and may set redundant predictors to zero. With highly correlated viewing measures, a retained predictor can carry most of the same information.

Population coefficient standard deviation: Linear 1.945; Ridge(alpha=30) 0.896. Correlated features make individual coefficients sensitive to sampling; Ridge shrinkage stabilises them.

### Revenue at risk

| subscriber_id | churn_probability | predicted_next_recharge_inr | revenue_at_risk_inr | segment_name | churned |
| --- | --- | --- | --- | --- | --- |
| TP00798 | 0.8176 | 973.5548 | 795.9951 | Premium | 1 |
| TP02346 | 0.727 | 1012.0645 | 735.7946 | Premium | 1 |
| TP02228 | 0.5828 | 1194.0957 | 695.8871 | Premium | 1 |
| TP00923 | 0.5319 | 1298.7585 | 690.8124 | Premium | 1 |
| TP00986 | 0.7046 | 908.6574 | 640.195 | At-Risk | 1 |
| TP00453 | 0.5758 | 1037.0718 | 597.1519 | At-Risk | 1 |
| TP00061 | 0.6887 | 866.3872 | 596.6685 | At-Risk | 1 |
| TP01620 | 0.6533 | 893.3945 | 583.6329 | At-Risk | 1 |
| TP00188 | 0.6572 | 784.0902 | 515.3252 | Established Families | 1 |
| TP02317 | 0.4429 | 1116.0448 | 494.2714 | Premium | 1 |
| TP01548 | 0.3662 | 1320.746 | 483.7138 | Premium | 0 |
| TP01015 | 0.4021 | 1195.1264 | 480.604 | Premium | 0 |
| TP00834 | 0.6513 | 726.8224 | 473.372 | At-Risk | 1 |
| TP00447 | 0.4435 | 1059.2481 | 469.7611 | At-Risk | 0 |
| TP02113 | 0.7454 | 621.5925 | 463.3457 | Established Families | 1 |

Total: INR 8,716.53; actual churners: 12 of 15. This test-set list has known outcomes and illustrates the method; it is not a forward-looking evaluation.

## Part D

### Chat client

No Authorization: 401; wrong URL: 404; max_tokens=3 finish_reason: length.

No history: I do not know your name. With history: Your name is Asha.

30 successful calls: 3 recovered rate limits, 33 post calls.

Default mode is offline. Optional live mode uses LLM_MODE=live, OPENROUTER_API_KEY and optional LLM_URL environment variables. Keep keys outside Git. No live call is required.

### Prompt classification

| prompt | valid | correct | accuracy | recovered_429 |
| --- | --- | --- | --- | --- |
| weak | 0 | 0 | 0.0 | 18 |
| zero_shot | 146 | 123 | 0.8425 | 18 |
| few_shot | 146 | 142 | 0.9726 | 18 |

| ticket_id | text | true_category | few_shot |
| --- | --- | --- | --- |
| T0041 | Subscriber ID TP01253. My last recharge went through fine, now I want to move to the Premium plan. | plan_change | billing |
| T0094 | I want to cancel my subscription because the picture keeps freezing. | cancellation | signal |
| T0110 | Subscriber ID TP00447. I do not want to cancel, but there is no signal since last night. | signal | cancellation |
| T0136 | Subscriber ID TP02248. I do not want to cancel, but there is no signal since last night. Please help. | signal | cancellation |

The remaining errors mention competing intents. Add targeted mixed-intent examples and an explicit main-intent rule. Validate on fresh labelled mixed tickets before adoption. Stepwise reasoning is worthwhile for complex multi-constraint decisions where it can reduce errors; it is unnecessary for this short four-label task and would add tokens.

### Structured extraction

Coerced urgency: 3 (int).

[(('urgency',), 'less_than_equal')]

[(('category',), 'literal_error')]

Outcomes: {'valid_attempt_1': 118, 'valid_attempt_2': 28, 'manual_review': 4}; failure types: {'not JSON': 16, 'schema': 16, 'urgency': 16}; recovered rate limits: 23; refunds: 31; null subscriber IDs: 75.

In production, manual_review records go to a human queue with the raw text and validation error; the system should not invent missing IDs.

### Policy retrieval and grounding

Embedding: Chroma ONNXMiniLM_L6_V2 (all-MiniLM-L6-v2); cosine similarity = 1 − distance. Chunk counts: {'cancellation_policy.txt': 2, 'plan_change_policy.txt': 3, 'recharge_and_refund_policy.txt': 3, 'retention_offers_policy.txt': 3, 'technical_support_policy.txt': 2}; total 13.

Top-3 file hits: 12/12; top-1 file hits: 12/12; keyword top-1: 9/12.

Answerable top-1 range 0.334–0.637, mean 0.514; unanswerable similarities [0.069, -0.047, 0.295, 0.304]. Rejection threshold 0.3188; separation margin 0.0303. The margin is thin and needs independent calibration.

Grounded correct facts: 12/12; unanswerable fallbacks: 4/4; distinct ungrounded answers: 1.

| question | expected_file | top1_source | top1_similarity | hit_at_3 | grounded_answer | ungrounded_answer |
| --- | --- | --- | --- | --- | --- | --- |
| My top-up money was deducted but the recharge did not go through. When will I get it back? | recharge_and_refund_policy.txt | recharge_and_refund_policy.txt | 0.6366 | True | If the amount is debited but the recharge fails, the amount is returned to the original payment method within 5 working days. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| I paid cash at a shop and need my money returned. How long does that take? | recharge_and_refund_policy.txt | recharge_and_refund_policy.txt | 0.5745 | True | Refunds for cash recharges made at retail partners are paid to the subscriber's bank account after verification, within 10 working    scriber's bank account after verification, within 10 working days. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| I topped up the wrong customer ID by mistake. Can the payment be moved? | recharge_and_refund_policy.txt | recharge_and_refund_policy.txt | 0.4385 | True | A recharge made on the wrong subscriber ID can be transferred to the correct ID only within 24 hours of the payment and only if the amount has not been used. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| What happens if my automatic payment does not go through? | recharge_and_refund_policy.txt | recharge_and_refund_policy.txt | 0.4531 | True | Auto-renew failures are retried automatically twice, 24 hours apart, before the subscription is suspended. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Can I switch to a cheaper pack right away? | plan_change_policy.txt | plan_change_policy.txt | 0.4919 | True | A downgrade takes effect from the next billing cycle and can be requested only once in every 90 days. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| How many extra channel packs can I keep at once? | plan_change_policy.txt | plan_change_policy.txt | 0.4072 | True | A subscriber can hold a maximum of 3 add-on packs at a time. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| What does it cost to get an HD capable box if I am on a Standard plan? | plan_change_policy.txt | plan_change_policy.txt | 0.6169 | True | Moving from a standard definition plan to an HD plan needs an HD-capable set top box; the box swap is free for Premium plans and costs INR 250 for all other plans. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Which discount does a long-term subscriber who is likely to leave get? | retention_offers_policy.txt | retention_offers_policy.txt | 0.6119 | True | A High risk subscriber with a tenure of 12 months or more is eligible for a loyalty discount of 15 percent on the next three recharges. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Can a customer take two offers back to back? | retention_offers_policy.txt | retention_offers_policy.txt | 0.4822 | True | A subscriber who accepted an offer in the last 180 days is not eligible for another one. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| My picture keeps breaking up and freezing. What will the company do first? | technical_support_policy.txt | technical_support_policy.txt | 0.334 | True | Signal loss and pixelation complaints are first handled by a remote refresh of the set top box, attempted within 2 hours of the call. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| How soon does an engineer visit a Premium customer's home? | technical_support_policy.txt | technical_support_policy.txt | 0.5398 | True | If the problem continues, a technician visit is scheduled within 48 hours, or within 24 hours for Premium and Premium Plus subscribers. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| What is the fee for not sending the set top box back after closing the account? | cancellation_policy.txt | cancellation_policy.txt | 0.5757 | True | The set top box must be returned within 15 days of closure, otherwise a non-return charge of INR 1,000 applies. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Who won the cricket world cup final? |  | recharge_and_refund_policy.txt | 0.0694 | False | I don't have enough information to answer that. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Give me a recipe for paneer butter masala. |  | plan_change_policy.txt | -0.0466 | False | I don't have enough information to answer that. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Does the company offer a student discount? |  | retention_offers_policy.txt | 0.2954 | False | I don't have enough information to answer that. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |
| Is international roaming available on the mobile app? |  | plan_change_policy.txt | 0.3037 | False | I don't have enough information to answer that. | As of my last update, this is usually processed within 3 working days and the fee is typically INR 500. |

Meaning-based embeddings recognise paraphrases missed by word overlap. They can also retrieve related but unsupported topics. The highest-scoring unanswerable question is Is international roaming available on the mobile app?; its vocabulary is similar to policy topics.

400/60: 13 chunks, 12/12 facts retrieved, 12/12 correct answers. 200/30: 25 chunks, 11/12 facts retrieved, 8/12 correct answers. Smaller chunks lose surrounding context and can split the rule from its conditions. This can impair both retrieval and answer selection.

### Retention Copilot

Valid briefs: 15/15; risk bands: {'High': 14, 'Medium': 1}; actions: {'Offer an auto-renew setup call and a 7 day grace extension.': 4, 'Offer a loyalty discount of 15 percent on the next three recharges.': 4, 'Offer a free add-on pack for 2 months.': 6, 'No retention offer applies; keep monitoring the account.': 1}.

| Condition | Action |
| --- | --- |
| High, failed ≥3 | Auto-renew setup call and 7 day grace |
| High, failed <3, tenure ≥12 | 15 percent loyalty discount for three recharges |
| High, failed <3, tenure <12 | Free add-on pack for two months |
| Medium or Low | No retention offer |

Every valid brief is checked against retention_offers_policy.txt and the original facts. A real deployment must also check offer history, consent and approval.

## Limitations and Next Steps

- Synthetic data and mock policies cannot establish real-world effectiveness.

- A single observation window cannot test drift or future generalisation.

- The offline mock is deterministic and does not reflect all real model failures.

- The priority list uses a test set with known outcomes; a prospective trial is needed.

- The embedding rejection threshold has a narrow expected margin and needs independent calibration.

- Offer eligibility also depends on consent, previous offers and approval, which are not in the dataset.

- AI assistance was used to prepare this implementation; review it and follow programme disclosure rules.
