"""Ticket classification and structured extraction experiments."""
import json
from collections import Counter
from typing import Literal,Optional
import pandas as pd
from pydantic import BaseModel,Field,ValidationError
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser,PydanticOutputParser
from llm_client import call_llm,invoke_prompt,prompt_messages,reset_client,stats,demonstrate
from common import report,table

LABELS=['billing','signal','plan_change','cancellation']

class TicketRecord(BaseModel):
    subscriber_id: Optional[str]
    category: Literal['billing','signal','plan_change','cancellation','other']
    urgency: int=Field(ge=1,le=5)
    wants_refund: bool


def validated_call(messages,parser,check=None,max_retries=2):
    """Keep original messages, append bad reply and validation error, then retry."""
    conversation=list(messages); errors=[]; first=None
    for attempt in range(1,max_retries+2):
        raw=call_llm(conversation)
        try:
            obj=parser.parse(raw)
            if check: check(obj)
            return obj,attempt,first,errors
        except Exception as exc:
            if first is None:
                try: json.loads(raw); first='schema'
                except (ValueError,TypeError): first='not JSON'
            errors.append(str(exc))
            conversation.extend([{'role':'assistant','content':raw},{'role':'user','content':'VALIDATION ERROR: '+str(exc)}])
    return None,max_retries+1,first,errors


def classification():
    """Compare weak, zero-shot and few-shot prompts on readable tickets."""
    data=pd.read_csv('data/raw/tickets.csv'); data=data[data.text!='...'].copy()
    examples=pd.read_csv('data/raw/few_shot_examples.csv')
    strong='TICKET CLASSIFIER. You are a support triage analyst. Classify the main intent. Allowed labels: billing, signal, plan_change, cancellation. Return only the label. Do not invent labels.'
    few=strong+'\n'+'\n'.join(f'Ticket: {r.text}\nLabel: {r.label}' for r in examples.itertuples())
    rows=[]
    for name,system in [('weak','TICKET CLASSIFIER. Classify the ticket.'),('zero_shot',strong),('few_shot',few)]:
        reset_client(); chain=ChatPromptTemplate.from_messages([('system',system),('human','{ticket}')]) | invoke_prompt | StrOutputParser()
        data[name]=[chain.invoke({'ticket':t}) for t in data.text]
        rows.append(dict(prompt=name,valid=int(data[name].isin(LABELS).sum()),correct=int((data[name]==data.true_category).sum()),accuracy=(data[name]==data.true_category).mean(),recovered_429=stats['rate_limits']))
    data[['ticket_id','true_category','zero_shot','few_shot']].to_csv('outputs/ticket_classification.csv',index=False)
    errors=data[data.few_shot!=data.true_category][['ticket_id','text','true_category','few_shot']]
    return ['### Prompt classification',table(pd.DataFrame(rows).round(4)),table(errors),'The remaining errors mention competing intents. Add targeted mixed-intent examples and an explicit main-intent rule. Validate on fresh labelled mixed tickets before adoption. Stepwise reasoning is worthwhile for complex multi-constraint decisions where it can reduce errors; it is unnecessary for this short four-label task and would add tokens.']


def extraction():
    """Validate all tickets, retry incorrect output, and queue persistent failures."""
    base={'subscriber_id':None,'category':'billing','urgency':'3','wants_refund':False}
    demo=[f'Coerced urgency: {TicketRecord.model_validate(base).urgency} (int).']
    for patch in [{'urgency':9},{'category':'refund'}]:
        try: TicketRecord.model_validate({**base,**patch})
        except ValidationError as e: demo.append(str([(x['loc'],x['type']) for x in e.errors()]))
    parser=PydanticOutputParser(pydantic_object=TicketRecord)
    prompt=ChatPromptTemplate.from_messages([('system','TICKET EXTRACTOR. Extract ticket details. {format_instructions}'),('human','{ticket}')]).partial(format_instructions=parser.get_format_instructions())
    # Capture the raw completion so failed parses can be sent back to the model.
    chain=prompt | invoke_prompt | parser
    reset_client(); counts=Counter(); kinds=Counter(); refunds=nulls=0
    with open('outputs/ticket_extractions.jsonl','w',encoding='utf-8') as f:
        for row in pd.read_csv('data/raw/tickets.csv').itertuples():
            messages=prompt_messages(prompt.invoke({'ticket':row.text}))
            obj,attempts,first,errors=validated_call(messages,parser)
            status='valid' if obj else 'manual_review'; counts['manual_review' if not obj else f'valid_attempt_{attempts}']+=1
            if first: kinds[first]+=1
            if first=='schema':
                kinds['urgency' if 'urgency' in errors[0] else 'category']+=1
            if obj: refunds+=int(obj.wants_refund); nulls+=int(obj.subscriber_id is None)
            f.write(json.dumps({'ticket_id':row.ticket_id,'status':status,'attempts':attempts,'record':obj.model_dump() if obj else None})+'\n')
    return ['### Structured extraction',*demo,f'Outcomes: {dict(counts)}; failure types: {dict(kinds)}; recovered rate limits: {stats["rate_limits"]}; refunds: {refunds}; null subscriber IDs: {nulls}.','In production, manual_review records go to a human queue with the raw text and validation error; the system should not invent missing IDs.']


def main():
    """Run the client and ticket demonstrations and write their report."""
    report('d_tickets',['### Chat client',*demonstrate(),*classification(),*extraction()])

if __name__=='__main__': main()
