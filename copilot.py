"""Generate validated retention briefs from SQL, churn scores, segments and policies."""
import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Literal
import pandas as pd
import joblib
from pydantic import BaseModel
from langchain_core.output_parsers import PydanticOutputParser
from features import build_features
from policy_retrieval import PolicyStore,format_context
from llm_client import reset_client
from tickets import validated_call
from common import report,table

class RetentionBrief(BaseModel):
    subscriber_id:str
    risk_band:Literal['High','Medium','Low']
    recommended_action:str
    policy_source:str


def expected_action(band,tenure,failed):
    """Return the action defined by the retention policy priority rules."""
    if band!='High': return 'No retention offer applies; keep monitoring the account.'
    if failed>=3: return 'Offer an auto-renew setup call and a 7 day grace extension.'
    if tenure>=12: return 'Offer a loyalty discount of 15 percent on the next three recharges.'
    return 'Offer a free add-on pack for 2 months.'


class Copilot:
    """Load trained artefacts once for consistent brief generation."""
    def __init__(self):
        """Load model, score table, segments and retrieval store."""
        self.model=joblib.load('outputs/churn_model.joblib'); self.priority=pd.read_csv('outputs/retention_priority.csv').set_index('subscriber_id'); self.segments=pd.read_csv('outputs/segments.csv').set_index('subscriber_id'); self.store=PolicyStore()

    def build_brief(self,subscriber_id):
        """Re-score one subscriber, retrieve policy and validate the model reply."""
        with sqlite3.connect('data/tataplay.db') as db:
            sub=pd.read_sql_query('SELECT * FROM subscribers WHERE subscriber_id=?',db,params=(subscriber_id,))
            recharge=pd.read_sql_query('SELECT * FROM recharges WHERE subscriber_id=? AND recharge_date >= ? AND recharge_date < ?',db,params=(subscriber_id,'2025-10-01','2026-04-01'))
            sql=db.execute("SELECT s.tenure_months, COALESCE(SUM(CASE WHEN r.status='failed' THEN 1 ELSE 0 END),0) FROM subscribers s LEFT JOIN recharges r ON s.subscriber_id=r.subscriber_id AND r.recharge_date >= '2025-10-01' AND r.recharge_date < '2026-04-01' WHERE s.subscriber_id=? GROUP BY s.subscriber_id",(subscriber_id,)).fetchone()
        features=build_features(sub,recharge); tenure,failed=map(int,sql); assert failed==int(features.n_failed_6m.iloc[0]); probability=float(self.priority.loc[subscriber_id,'churn_probability']); predicted=float(self.model.predict_proba(features)[:,1][0]); assert round(probability,4)==round(predicted,4)
        band='High' if probability>=.4 else 'Medium' if probability>=.2 else 'Low'; segment=self.segments.loc[subscriber_id,'segment_name']
        facts=dict(subscriber_id=subscriber_id,risk_band=band,tenure_months=tenure,failed_recharges_6m=failed,segment=segment)
        chunks=self.store.retrieve(f'retention offer for a {band} risk subscriber with {tenure} months tenure and {failed} failed recharges')
        user='FACTS:\n'+'\n'.join(f'{k}: {v}' for k,v in facts.items())+'\n\nPOLICY CONTEXT:\n'+format_context(chunks)
        def check(obj):
            if obj.subscriber_id!=subscriber_id or obj.risk_band!=band: raise ValueError('Inconsistent facts')
            if obj.policy_source not in self.store.files or obj.policy_source not in [c['source'] for c in chunks]: raise ValueError('Unverified source')
            if obj.policy_source!='retention_offers_policy.txt' or obj.recommended_action!=expected_action(band,tenure,failed): raise ValueError('Action inconsistent with retention rule')
        parser=PydanticOutputParser(pydantic_object=RetentionBrief)
        obj,attempts,_,errors=validated_call([{'role':'system','content':'RETENTION BRIEF. Reply with one JSON object only. Use only the policy context.'},{'role':'user','content':user}],parser,check)
        return {'facts':{**facts,'churn_probability':probability},'status':'valid' if obj else 'manual_review','attempts':attempts,'brief':obj.model_dump() if obj else None,'errors':errors}


def build_brief(subscriber_id):
    """Public single-subscriber brief entry point."""
    return Copilot().build_brief(subscriber_id)


def main():
    """Write and summarise the 15 priority briefs."""
    reset_client(); cp=Copilot(); rows=[cp.build_brief(sid) for sid in cp.priority.index]
    with open('outputs/retention_briefs.jsonl','w',encoding='utf-8') as f:
        for row in rows: f.write(json.dumps(row)+'\n')
    valid=[r for r in rows if r['brief']]; bands=Counter(r['facts']['risk_band'] for r in rows); actions=Counter(r['brief']['recommended_action'] for r in valid)
    report('d_briefs',['### Retention Copilot',f'Valid briefs: {len(valid)}/15; risk bands: {dict(bands)}; actions: {dict(actions)}.',table(pd.DataFrame([('High, failed ≥3','Auto-renew setup call and 7 day grace'),('High, failed <3, tenure ≥12','15 percent loyalty discount for three recharges'),('High, failed <3, tenure <12','Free add-on pack for two months'),('Medium or Low','No retention offer')],columns=['Condition','Action'])), 'Every valid brief is checked against retention_offers_policy.txt and the original facts. A real deployment must also check offer history, consent and approval.'])

if __name__=='__main__': main()
