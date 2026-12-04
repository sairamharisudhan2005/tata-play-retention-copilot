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
