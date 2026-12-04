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
