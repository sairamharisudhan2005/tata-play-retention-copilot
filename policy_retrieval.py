"""Semantic retrieval over fictional policy documents with cosine distance."""
from pathlib import Path
import re
import pandas as pd
import chromadb
from chromadb.utils import embedding_functions
import mock_llm
from llm_client import call_llm,reset_client
from common import report,table

FALLBACK="I don't have enough information to answer that."


def chunk_text(text,size=400,overlap=60):
    """Return overlapping character slices, skipping fully repeated tails."""
    if not 0<=overlap<size: raise ValueError('Invalid overlap')
    return [text[i:i+size] for i in range(0,len(text),size-overlap) if i+overlap<len(text)]


class PolicyStore:
    """An in-memory Chroma collection using MiniLM ONNX embeddings."""
    def __init__(self,size=400,overlap=60):
        """Embed all chunks and attach their file and ordinal metadata."""
        self.client=chromadb.Client(); self.collection=self.client.create_collection(name=f'policy_{size}_{overlap}',embedding_function=embedding_functions.ONNXMiniLM_L6_V2(),metadata={'hnsw:space':'cosine'})
        self.files={p.name:p.read_text(encoding='utf-8') for p in sorted(Path('data/policies').glob('*.txt'))}
        ids=[]; texts=[]; meta=[]; self.counts={}
        for source,text in self.files.items():
            chunks=chunk_text(text,size,overlap); self.counts[source]=len(chunks)
            for i,chunk in enumerate(chunks):
                ids.append(f'{source}:{i}'); texts.append(chunk); meta.append({'source':source,'chunk':i})
        self.collection.add(ids=ids,documents=texts,metadatas=meta)

    def retrieve(self,query,k=3):
        """Return top chunks with source and cosine similarity."""
        q=self.collection.query(query_texts=[query],n_results=k,include=['documents','metadatas','distances'])
        return [dict(source=m['source'],similarity=1-float(d),text=t) for m,d,t in zip(q['metadatas'][0],q['distances'][0],q['documents'][0])]

    def answer(self,question,threshold):
        """Reject weak retrieval or ask the mock to answer only from context."""
        chunks=self.retrieve(question)
        if chunks[0]['similarity']<threshold: return FALLBACK,[]
        answer=call_llm([{'role':'system','content':'POLICY ASSISTANT. Answer using only the context. If insufficient, say you do not have enough information.'},{'role':'user','content':'CONTEXT:\n'+format_context(chunks)+'\nQUESTION:\n'+question}])
        return answer,list(dict.fromkeys(c['source'] for c in chunks))


def format_context(chunks):
    """Format source markers and text exactly as the mock expects."""
    return '\n\n'.join(f'[{c["source"]}]\n{c["text"]}' for c in chunks)


def keyword_file(question,files):
    """Select the file with maximum non-stopword overlap, alphabetically on ties."""
    def words(t): return set(re.findall(r'[a-z]+',t.lower()))-mock_llm.STOP
    q=words(question)
    return max(sorted(files),key=lambda f:len(q & words(files[f])))


def main():
    """Evaluate retrieval, grounded answers and chunk-size sensitivity."""
    reset_client(); store=PolicyStore(); questions=pd.read_csv('data/raw/policy_eval.csv',keep_default_na=False)
    found=[store.retrieve(q) for q in questions.question]; answerable=questions.expected_file!=''
    sim=[r[0]['similarity'] for r in found]; yes=[s for s,a in zip(sim,answerable) if a]; no=[s for s,a in zip(sim,answerable) if not a]
    threshold=(min(yes)+max(no))/2; rows=[]; hits=top1=keyword=correct=fallback=fact_hits=0
    for row,chunks in zip(questions.itertuples(),found):
        hit=bool(row.expected_file and row.expected_file in [c['source'] for c in chunks]); hits+=hit
        if row.expected_file:
            top1+=chunks[0]['source']==row.expected_file; keyword+=keyword_file(row.question,store.files)==row.expected_file
            fact_hits+=any(row.expected_fact in c['text'] for c in chunks)
        grounded,_=store.answer(row.question,threshold)
        ungrounded=call_llm([{'role':'system','content':'POLICY ASSISTANT. Answer the question.'},{'role':'user','content':row.question}])
        if row.expected_file: correct+=row.expected_fact in grounded
        else: fallback+=grounded==FALLBACK
        rows.append(dict(question=row.question,expected_file=row.expected_file,top1_source=chunks[0]['source'],top1_similarity=chunks[0]['similarity'],hit_at_3=hit,grounded_answer=grounded,ungrounded_answer=ungrounded))
    df=pd.DataFrame(rows); df.to_csv('outputs/rag_eval.csv',index=False)
    small=PolicyStore(200,30); small_facts=small_answers=0
    for row in questions[answerable].itertuples():
        chunks=small.retrieve(row.question); small_facts+=any(row.expected_fact in c['text'] for c in chunks)
        result,_=small.answer(row.question,threshold); small_answers+=row.expected_fact in result
    blocks=['### Policy retrieval and grounding',f'Embedding: Chroma ONNXMiniLM_L6_V2 (all-MiniLM-L6-v2); cosine similarity = 1 − distance. Chunk counts: {store.counts}; total {sum(store.counts.values())}.',f'Top-3 file hits: {hits}/12; top-1 file hits: {top1}/12; keyword top-1: {keyword}/12.',f'Answerable top-1 range {min(yes):.3f}–{max(yes):.3f}, mean {sum(yes)/len(yes):.3f}; unanswerable similarities {list(map(lambda x:round(x,3),no))}. Rejection threshold {threshold:.4f}; separation margin {min(yes)-max(no):.4f}. The margin is thin and needs independent calibration.',f'Grounded correct facts: {correct}/12; unanswerable fallbacks: {fallback}/4; distinct ungrounded answers: {df.ungrounded_answer.nunique()}.',table(df.round(4)), 'Meaning-based embeddings recognise paraphrases missed by word overlap. They can also retrieve related but unsupported topics. The highest-scoring unanswerable question is '+questions.loc[~answerable].iloc[no.index(max(no))].question+'; its vocabulary is similar to policy topics.',f'400/60: {sum(store.counts.values())} chunks, {fact_hits}/12 facts retrieved, {correct}/12 correct answers. 200/30: {sum(small.counts.values())} chunks, {small_facts}/12 facts retrieved, {small_answers}/12 correct answers. Smaller chunks lose surrounding context and can split the rule from its conditions. This can impair both retrieval and answer selection.']
    report('d_rag',blocks)

if __name__=='__main__': main()
