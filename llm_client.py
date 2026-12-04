"""Shared chat client with bounded retries and explicit errors."""
import os
import time
import warnings
import mock_llm

BASE_DELAY=.05
stats={'rate_limits':0,'truncated':0,'post_calls':0}


def reset_client():
    """Reset mock and statistics before each independent experiment."""
    mock_llm.reset()
    for key in stats: stats[key]=0


def call_llm(messages,temperature=0.0,max_tokens=300):
    """Call the configured chat endpoint; retry only HTTP 429 three times."""
    if os.environ.get('LLM_MODE')=='live':
        import requests
        key=os.environ.get('OPENROUTER_API_KEY')
        if not key: raise ValueError('OPENROUTER_API_KEY is required in live mode')
        post=requests.post
        url=os.environ.get('LLM_URL',mock_llm.URL)
    else:
        post=mock_llm.post; url=mock_llm.URL; key='offline-demo'
    headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}
    payload={'model':'openai/gpt-4o-mini','messages':messages,'temperature':temperature,'max_tokens':max_tokens}
    for attempt in range(4):
        stats['post_calls']+=1
        response=post(url,headers=headers,json=payload,timeout=30)
        if response.status_code==429:
            stats['rate_limits']+=1
            if attempt==3: raise RuntimeError('HTTP 429: retry budget exhausted')
            time.sleep(BASE_DELAY*2**attempt); continue
        if response.status_code!=200:
            raise RuntimeError(f'HTTP {response.status_code}: {response.text}')
        choice=response.json()['choices'][0]
        if choice['finish_reason']=='length':
            stats['truncated']+=1; warnings.warn('LLM response truncated by max_tokens')
        return choice['message']['content']
    raise RuntimeError('Unreachable retry state')


def prompt_messages(value):
    """Convert LangChain prompt value into API message dictionaries."""
    roles={'system':'system','human':'user','ai':'assistant'}
    return [{'role':roles[m.type],'content':m.content} for m in value.to_messages()]


def invoke_prompt(value):
    """Invoke chat completion from a LangChain prompt value."""
    return call_llm(prompt_messages(value))


def demonstrate():
    """Run the required HTTP, truncation, context and retry experiments."""
    msg=[{'role':'user','content':'Hello'}]; p={'model':'openai/gpt-4o-mini','messages':msg}
    headers={'Authorization':'Bearer demo'}
    reset_client(); missing=mock_llm.post(mock_llm.URL,json=p).status_code
    reset_client(); wrong=mock_llm.post('https://wrong.invalid',headers=headers,json=p).status_code
    reset_client(); short=mock_llm.post(mock_llm.URL,headers=headers,json={**p,'max_tokens':3}).json()['choices'][0]['finish_reason']
    reset_client(); question={'role':'user','content':'What is my name?'}; alone=call_llm([question]); history=call_llm([{'role':'user','content':'My name is Asha.'},{'role':'assistant','content':'Nice to meet you.'},question])
    reset_client()
    for _ in range(30): call_llm(msg)
    return [f'No Authorization: {missing}; wrong URL: {wrong}; max_tokens=3 finish_reason: {short}.',f'No history: {alone} With history: {history}',f'30 successful calls: {stats["rate_limits"]} recovered rate limits, {stats["post_calls"]} post calls.', 'Default mode is offline. Optional live mode uses LLM_MODE=live, OPENROUTER_API_KEY and optional LLM_URL environment variables. Keep keys outside Git. No live call is required.']
