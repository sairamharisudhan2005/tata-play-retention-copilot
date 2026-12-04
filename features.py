import pandas as pd
import numpy as np

NUM = [
    'tenure_months', 'age', 'add_on_count',
    'monthly_recharge_inr', 'hours_watched_per_week',
    'hd_hours_per_week', 'sports_hours_per_week',
    'channels_watched', 'support_calls_90d',
    'n_success_6m', 'n_failed_6m', 'recency_days'
]

CAT = ['city', 'plan_id', 'payment_mode', 'auto_renew']

SNAP = pd.Timestamp('2026-03-31')


def build_features(subscribers, recharges):
    """Build subscriber features."""
    r = recharges.copy()
    r['recharge_date'] = pd.to_datetime(
        r['recharge_date'], format='mixed'
    )
    r = r[r['recharge_date'].between('2025-10-01', SNAP)]
    s = subscribers.copy()

    for status, col in [
        ('success', 'n_success_6m'),
        ('failed', 'n_failed_6m')
    ]:
        counts = r[r.status == status].groupby(
            'subscriber_id'
        ).size().to_dict()

        s[col] = [
            counts.get(sid, 0) for sid in s.subscriber_id
        ]

    last = r[r.status == 'success'].groupby(
        'subscriber_id'
    ).recharge_date.max().to_dict()

    s['recency_days'] = [
        (SNAP - last[sid]).days if sid in last else np.nan
        for sid in s.subscriber_id
    ]

    for col in NUM:
        s[col] = pd.Series(
            [float(v) if pd.notna(v) else np.nan for v in s[col]],
            index=s.index, dtype='float64'
        )

    for col in CAT:
        s[col] = pd.Series(
            [v if pd.notna(v) else np.nan for v in s[col]],
            index=s.index, dtype=object
        )

    return s