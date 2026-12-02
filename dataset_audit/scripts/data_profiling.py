from common import *
import math,statistics
def summary(xs,prefix):
 if not xs:return {prefix+'_status':'UNAVAILABLE'}
 v=sorted(xs);n=len(v)
 d={prefix+'_mean':sum(v)/n,prefix+'_min':v[0],prefix+'_max':v[-1]}
 for p in [25,50,75,90,95,99]:
  at=(n-1)*p/100;lo=int(at);d[prefix+'_p'+str(p)]=v[lo]+(v[min(lo+1,n-1)]-v[lo])*(at-lo)
 return d
PHONE=re.compile(r'(?<!\d)(?:\+84|0)[\s.-]?[1-9](?:[\s.-]?\d){8,9}(?!\d)')
LONG=re.compile(r'(?<!\d)\d{9,19}(?!\d)')
EMAIL=re.compile(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}')
def profile(k,p,rs):
 n=len(rs);labels=Counter(r['label'] for r in rs);text=[r['text'] for r in rs]
 valid=[r for r in rs if r['text'].strip()]
 direct_next=sum(bool(r['next']) for r in rs);rationale=sum(bool(r['rationale']) for r in rs)
 full=sum(bool(r['text']) and (r['label']=='non_scam' or r['label']=='scam' and bool(r['next']) and bool(r['rationale'])) for r in rs) if k=='DS01' else 0
 ids=[r['entity_id'] for r in rs if r['entity_id'] is not None]
 st={'dataset':k,'component':p,'count_basis':'EXACT_LOCAL_COMPONENT','records':n,'unique_source_ids':len(set(ids)) if ids else 'UNVERIFIED','unique_texts':len(set(text)),'unique_conversations':'UNVERIFIED' if k in ['DS01','DB04'] else len(set(ids)) if len(ids)==n else 'UNVERIFIED','prefix_records':n if k=='DS01' else 'UNVERIFIED' if k=='DB04' else 0,'augmented_records':n if k=='DT03' and 'augmented' in p else sum(r['raw'].get('source_pool')=='augmented' for r in rs),'scam':labels['scam'],'non_scam':labels['non_scam'],'unknown':labels['unknown'],'imbalance_ratio':max(labels['scam'],labels['non_scam'])/min(labels['scam'],labels['non_scam']) if min(labels['scam'],labels['non_scam']) else 'N/A','empty_text_records':n-len(valid),'exact_duplicate_excess':n-len(set(text)),'normalized_duplicate_excess':n-len(set(norm(t) for t in text)),'unique_scenarios':len(set(r['scenario'] for r in rs if r['scenario'])),'label_valid_rate':(n-labels['unknown'])/n if n else None,'explicit_turn_structure_rate':sum(bool(r['turns']) for r in rs)/n if n else None,'direct_next_count':direct_next,'candidate_next_pairs':sum(r['candidate_next_pairs'] for r in rs),'rationale_present':rationale,'intent_annotation_records':sum(bool(r['raw'].get('mastermind_plan') or any('current_phase' in t or 'tactic_hint' in t for t in r['raw'].get('history',[]) if isinstance(t,dict))) for r in rs),'complete_csid_shape_records':full,'verified_ground_truth_records':'UNVERIFIED','direct_structural_samples':full,'deterministic_detection_candidates':sum(r['label']!='unknown' and bool(r['text']) for r in rs),'needs_prefix_rationale_annotation':sum(r['label']=='scam' and not(r['next'] and r['rationale']) for r in rs),'tokenizer':'NOT_SELECTED; token counts UNAVAILABLE','phone_pattern_records':sum(bool(PHONE.search(t)) for t in text),'long_number_pattern_records':sum(bool(LONG.search(t)) for t in text),'email_pattern_records':sum(bool(EMAIL.search(t)) for t in text),'roles':json.dumps(Counter(t['role'] for r in rs for t in r['turns']),ensure_ascii=False),'sources':json.dumps(Counter(r['source'] for r in rs),ensure_ascii=False)}
 st.update(summary([len(t) for t in text],'chars'));st.update(summary([len(t.split()) for t in text],'whitespace_words'));st.update(summary([len(r['turns']) for r in rs if r['turns']],'explicit_turns'))
 return st
