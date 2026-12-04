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
