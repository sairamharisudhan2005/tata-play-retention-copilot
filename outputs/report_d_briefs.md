### Retention Copilot

Valid briefs: 15/15; risk bands: {'High': 14, 'Medium': 1}; actions: {'Offer an auto-renew setup call and a 7 day grace extension.': 4, 'Offer a loyalty discount of 15 percent on the next three recharges.': 4, 'Offer a free add-on pack for 2 months.': 6, 'No retention offer applies; keep monitoring the account.': 1}.

| Condition | Action |
| --- | --- |
| High, failed ≥3 | Auto-renew setup call and 7 day grace |
| High, failed <3, tenure ≥12 | 15 percent loyalty discount for three recharges |
| High, failed <3, tenure <12 | Free add-on pack for two months |
| Medium or Low | No retention offer |

Every valid brief is checked against retention_offers_policy.txt and the original facts. A real deployment must also check offer history, consent and approval.
