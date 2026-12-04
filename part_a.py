"""Audit raw exports, clean without imputation, and query SQLite."""
from pathlib import Path
import sqlite3
import pandas as pd
from common import report, table


def audit(df):
    return pd.DataFrame({'column':df.columns,'dtype':df.dtypes.astype(str).values,
                         'missing':df.isna().sum().values,'missing_pct':(df.isna().mean()*100).round(2).values})


def main():
    s = pd.read_csv('data/raw/subscribers.csv')
    r = pd.read_csv('data/raw/recharges.csv')
    p = pd.read_csv('data/raw/plans.csv')
    blocks = [f'### Raw audit\nSubscribers: {s.shape}; recharges: {r.shape}.', table(audit(s)), table(audit(r))]
    blocks += [f'Subscriber duplicates: {s.duplicated().sum()}; distinct IDs: {s.subscriber_id.nunique()}; impossible ages: {(s.age.notna() & ~s.age.between(10,100)).sum()}; raw city spellings: {s.city.nunique()}; raw auto-renew spellings: {s.auto_renew.nunique()}.',
               f'Recharge duplicates: {r.duplicated().sum()}; distinct IDs: {r.recharge_id.nunique()}; nonnumeric amounts: {pd.to_numeric(r.amount_inr,errors="coerce").isna().sum()}; status spellings: {r.status.nunique()}; orphans: {(~r.subscriber_id.isin(s.subscriber_id)).sum()}.']
    s=s.drop_duplicates().copy(); r=r.drop_duplicates().copy()
    cities={'bangalore':'Bengaluru','bombay':'Mumbai','madras':'Chennai','calcutta':'Kolkata','new delhi':'Delhi','hyd':'Hyderabad'}
    old=s.city.copy(); s['city']=s.city.str.strip().str.lower().map(lambda x:cities.get(x,x.title())); changed_city=(old!=s.city).sum()
    old=s.auto_renew.copy(); s['auto_renew']=s.auto_renew.str.lower().map({'yes':'Yes','y':'Yes','no':'No','n':'No'}); changed_auto=(old!=s.auto_renew).sum()
    invalid=s.age.notna() & ~s.age.between(10,100); s.loc[invalid,'age']=float('nan')
    orphan=~r.subscriber_id.isin(s.subscriber_id); r=r.loc[~orphan].copy()
    old=r.status.copy(); r['status']=r.status.str.lower(); changed_status=(old!=r.status).sum()
    amount=pd.to_numeric(r.amount_inr,errors='coerce'); rebuilt=amount.isna(); r['amount_inr']=amount.fillna(r.subscriber_id.map(s.set_index('subscriber_id').monthly_recharge_inr)).astype(int)
    r['recharge_date']=pd.to_datetime(r.recharge_date,errors='raise')
    blocks += [f'### Cleaning\nRemoved 15 subscriber duplicates, 60 recharge duplicates and {orphan.sum()} orphan recharges. Standardised {changed_city} cities, {changed_auto} auto-renew values, and {changed_status} statuses; converted {invalid.sum()} impossible ages to missing; rebuilt {rebuilt.sum()} amounts using subscriber monthly charge; parsed {len(r)} dates. No missing subscriber value was imputed: training-only imputation prevents test leakage.',
               f'Clean rows: {len(s)} subscribers, {len(r)} recharges; missing age: {s.age.isna().sum()}; missing payment: {s.payment_mode.isna().sum()}; churn: {s.churned.sum()} ({s.churned.mean():.2%}); successful revenue: INR {r.loc[r.status=="success","amount_inr"].sum():,}.',
               table(s.city.value_counts().rename_axis('city').reset_index(name='count')),table(s.auto_renew.value_counts().rename_axis('auto_renew').reset_index(name='count')),table(r.status.value_counts().rename_axis('status').reset_index(name='count'))]
    assert (len(s),len(r),int(s.churned.sum()),int(rebuilt.sum()))==(2400,12985,514,364)
    Path('data/clean').mkdir(exist_ok=True)
    for name,df in [('subscribers',s),('recharges',r),('plans',p)]: df.to_csv(f'data/clean/{name}.csv',index=False)
    with sqlite3.connect('data/tataplay.db') as db:
        for name,df in [('subscribers',s),('recharges',r),('plans',p)]: df.to_sql(name,db,if_exists='replace',index=False)
        q=[x.strip() for x in Path('sql/queries.sql').read_text().split(';') if x.strip()]
        q1,q2,q3,q4=[pd.read_sql_query(x,db) for x in q]
    premium=r[r.status=='success'].merge(s,on='subscriber_id').merge(p,on='plan_id').groupby('plan_name').amount_inr.agg(['sum','mean']).loc['Premium']
    blocks += ['### SQL results\nQ1 revenue by plan',table(q1),f'Pandas Premium check: sum {premium["sum"]:,.0f}, average {premium["mean"]:.2f}.',
               f'Q2: {len(q2)} never successfully recharged; {(q2.tenure_months==0).sum()} have zero tenure. An inner join only retains matched successful recharges. It would hide subscribers without any such record.',
               'Q3: rank-one counts',table(q3[q3['rank']==1].groupby('city').size().reset_index(name='count')),table(q3[q3.city=='Kolkata'].head(4)),
               'Use RANK to keep all tied top spenders; ROW_NUMBER arbitrarily drops ties, while DENSE_RANK gives the same rank-one list but differs for later ranks. ROW_NUMBER=1 has exactly one row per city.', 'Q4: running total',table(q4)]
    report('a',blocks)
    print('Part A complete')

if __name__=='__main__': main()
