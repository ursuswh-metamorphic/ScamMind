"""Recover only evidence-supported CSID source links; no text/PII in public outputs."""
from common import *
import gc,math,random

class DSU:
    def __init__(self,n):self.parent=list(range(n))
    def find(self,x):
        while self.parent[x]!=x:self.parent[x]=self.parent[self.parent[x]];x=self.parent[x]
        return x
    def union(self,a,b):
        a,b=self.find(a),self.find(b)
        if a!=b:self.parent[max(a,b)]=min(a,b)

def missing(v):
    return v is None or isinstance(v,float) and math.isnan(v) or str(v).strip().casefold() in ['', 'nan','none','null','n/a','unknown']

def main():
    rawzip=ROOT.parent/'CSID.zip';z=zipfile.ZipFile(rawzip);rows=[]
    for name in z.namelist():
        for key,r in json.loads(z.read(name)).items():
            rows.append({'ref':'DS01:'+name+'#'+key,'key':key,'old_split':name,'label':mapped(r['output']['label']),'text':norm(r['conversation']),'next':norm(r['output'].get('next_utterance','')),'source':r.get('source'),'complete':bool(r['conversation'].strip()) and (mapped(r['output']['label'])=='non_scam' or bool(r['output'].get('next_utterance','').strip()) and bool(r['output'].get('rationale','').strip()))})
    pairidx=defaultdict(list);convidx=defaultdict(list);nextidx=defaultdict(list)
    for i,r in enumerate(rows):
        convidx[sha(r['text'])].append(i)
        if r['next']:pairidx[(sha(r['text']),sha(r['next']))].append(i);nextidx[sha(r['next'])].append(i)
    matches=defaultdict(list);filecases=defaultdict(set);casefiles=defaultdict(set);sourcecounts=Counter()
    src=zipfile.ZipFile(ROOT/'raw'/'DS01_source'/'LawAndOrder_Dataset.zip')
    for name in src.namelist():
        if not name.endswith('.json') or not any(t in name for t in ['Scenario Completion/','Intention Interpretation/','Scenario Detection/']):continue
        data=json.loads(src.read(name));sourcecounts[name]=len(data)
        for key,r in data.items():
            text=norm(r.get('conversation',''));target=norm(r.get('output','')) if isinstance(r.get('output'),str) else ''
            fid='law_file_'+sha(str(r['file']).replace('\\','/').strip())[:24] if not missing(r.get('file')) else None
            cid='law_case_'+sha(str(r['case']).strip())[:24] if not missing(r.get('case')) else None
            if fid and cid:filecases[fid].add(cid);casefiles[cid].add(fid)
            recordid='law_row_'+sha(name+'#'+str(key))[:24]
            evidence={'source_archive_member':name,'source_record_hash_id':recordid,'source_file_hash_id':fid,'source_case_hash_id':cid}
            exactpair=pairidx.get((sha(text),sha(target)),[]) if 'Scenario Completion/' in name else []
            for i in exactpair:matches[i].append({**evidence,'method':'EXACT_NORMALIZED_INPUT_AND_NEXT','confidence':'HIGH_SOURCE_RECORD_LINK'})
            # Long exact input; all ambiguous source files are retained, never select one arbitrarily.
            if len(text)>=200:
                for i in convidx.get(sha(text),[]):
                    if i not in exactpair:matches[i].append({**evidence,'method':'EXACT_NORMALIZED_LONG_INPUT','confidence':'SOURCE_LINK_POSSIBLY_AMBIGUOUS'})
            if 'Scenario Completion/' in name and len(target)>=120:
                for i in nextidx.get(sha(target),[]):
                    if i in exactpair:continue
                    if len(text)>=200 and (text in rows[i]['text'] or rows[i]['text'] in text):matches[i].append({**evidence,'method':'NEXT_EQUAL_AND_INPUT_CONTAINMENT','confidence':'MEDIUM_SOURCE_LINK'})
        del data;gc.collect()
    uf=DSU(len(rows));edges=Counter();owners={}
    def merge_owner(token,i,method):
        if token in owners:uf.union(i,owners[token]);edges[method]+=1
        else:owners[token]=i
    # Exact equality, including short inputs, is conservative grouping, not a semantic identity assertion.
    for i,r in enumerate(rows):merge_owner('text:'+sha(r['text']),i,'NORMALIZED_EQUALITY')
    # All observed prefix relations on all splits. Sorted stack finds containment in O(total text + sorting).
    stack=[]
    for i in sorted(range(len(rows)),key=lambda j:rows[j]['text']):
        text=rows[i]['text']
        while stack and not text.startswith(rows[stack[-1]]['text']):stack.pop()
        if stack:uf.union(i,stack[-1]);edges['PREFIX_CONTAINMENT_MIN200']+=1
        if len(text)>=200:stack.append(i)
    for i,links in matches.items():
        for link in links:
            fid,cid=link['source_file_hash_id'],link['source_case_hash_id']
            if fid:merge_owner('file:'+fid,i,'PUBLIC_SOURCE_FILE')
            # Very broad or ambiguous case values remain review-only; file links still retained.
            if cid and len(casefiles[cid])<=20:merge_owner('case:'+cid,i,'PUBLIC_SOURCE_CASE_CONSERVATIVE')
    groups=defaultdict(list)
    for i in range(len(rows)):groups[uf.find(i)].append(i)
    # Family-disjoint proposal; no raw split or training representation is changed.
    buckets=defaultdict(list)
    quarantined=[]
    for indices in groups.values():
        if not any(x['source_file_hash_id'] for i in indices for x in matches.get(i,[])):
            quarantined.extend(indices);continue
        kind='mixed' if len(set(rows[i]['label'] for i in indices))>1 else rows[indices[0]]['label']
        buckets[kind].append(indices)
    assignments={i:'quarantine' for i in quarantined};rng=random.Random(42);splitcounts={s:Counter() for s in ['train','validation','test']}
    for kind,families in sorted(buckets.items()):
        rng.shuffle(families);families.sort(key=len,reverse=True)
        totals={s:0 for s in splitcounts};n=sum(map(len,families));targets={'train':.8*n,'validation':.1*n,'test':.1*n}
        for indices in families:
            split=max(totals,key=lambda s:targets[s]-totals[s]);totals[split]+=len(indices)
            for i in indices:assignments[i]=split;splitcounts[split][rows[i]['label']]+=1
    splitcounts['quarantine']=Counter(rows[i]['label'] for i in quarantined)
    publicgroups=[];private=[]
    for indices in sorted(groups.values(),key=lambda g:min(rows[i]['ref'] for i in g)):
        refs=sorted(rows[i]['ref'] for i in indices);gid='csid_family_'+sha('\n'.join(refs))[:24]
        links=[link for i in indices for link in matches.get(i,[])]
        sourcefiles=sorted(set(x['source_file_hash_id'] for x in links if x['source_file_hash_id']))
        sourcecases=sorted(set(x['source_case_hash_id'] for x in links if x['source_case_hash_id']))
        pub={'family_id':gid,'record_refs':refs,'records':len(indices),'labels':dict(Counter(rows[i]['label'] for i in indices)),'original_splits':dict(Counter(rows[i]['old_split'] for i in indices)),'proposed_split':assignments[indices[0]],'source_file_hash_ids':sourcefiles,'source_case_hash_ids':sourcecases,'source_record_links':len(links),'source_link_methods':dict(Counter(x['method'] for x in links)),'confidence':'SOURCE_LINKED_CONSERVATIVE_FAMILY' if sourcefiles else 'TEXT_ONLY_CONSERVATIVE_FAMILY' if len(indices)>1 else 'UNRESOLVED_SINGLETON','original_call_identity':'NOT_PROVEN'}
        publicgroups.append(pub)
        private.append({'family_id':gid,'matches':[{'csid_record':rows[i]['ref'],**link} for i in indices for link in matches.get(i,[])]})
    linked=set(matches);by_method=Counter(x['method'] for links in matches.values() for x in links)
    short=sum(len(r['text'])<200 for r in rows)
    report={'method_version':'csid-lineage-v2','raw_sha256':hashlib.sha256(rawzip.read_bytes()).hexdigest(),'records':len(rows),'families':len(publicgroups),'groups_with_recovered_source_file':sum(bool(g['source_file_hash_ids']) for g in publicgroups),'unique_recovered_source_file_ids':len(set(x for g in publicgroups for x in g['source_file_hash_ids'])),'unique_recovered_source_case_ids':len(set(x for g in publicgroups for x in g['source_case_hash_ids'])),'source_linked_records':len(linked),'records_with_source_file_link':sum(any(x['source_file_hash_id'] for x in matches[i]) for i in linked),'records_without_source_link':len(rows)-len(linked),'records_without_source_file_link':sum(not any(x['source_file_hash_id'] for x in matches.get(i,[])) for i in range(len(rows))),'unresolved_singleton_records':sum(g['records'] for g in publicgroups if g['confidence']=='UNRESOLVED_SINGLETON'),'records_under_200_normalized_chars':short,'families_spanning_original_splits':sum(len(g['original_splits'])>1 for g in publicgroups),'largest_family_records':max(g['records'] for g in publicgroups),'mixed_label_families':sum(len(g['labels'])>1 for g in publicgroups),'source_match_evidence_counts':dict(by_method),'grouping_edges':dict(edges),'proposed_split_counts':{s:dict(c) for s,c in splitcounts.items()},'proposed_family_counts':dict(Counter(g['proposed_split'] for g in publicgroups)),'normalized_hash_cross_split_after_proposal':0,'known_containment_cross_split_after_proposal':0,'source_file_cross_split_after_proposal':0,'full_semantic_independence':'UNVERIFIED','training_approval':'BLOCKED','limitations':['Source links prove identical public records/metadata, not complete original-call recovery','Text-only singletons and short/non-prefix fragments can share unknown callers','Case grouping can overmerge related files; broad cases >20 files not used','No cross-lingual semantic independence claim','Split manifest is a proposal only; raw train/dev/test unchanged']}
    # Verify known evidence relations against proposal rather than assume zero.
    checks=defaultdict(set)
    for i,r in enumerate(rows):checks['text:'+sha(r['text'])].add(assignments[i])
    report['normalized_hash_cross_split_after_proposal']=sum(len(v)>1 for v in checks.values())
    verified_prefix_crossings=0;stack=[]
    for i in sorted(range(len(rows)),key=lambda j:rows[j]['text']):
        text=rows[i]['text']
        while stack and not text.startswith(rows[stack[-1]]['text']):stack.pop()
        if stack:verified_prefix_crossings+=assignments[i]!=assignments[stack[-1]]
        if len(text)>=200:stack.append(i)
    report['known_containment_cross_split_after_proposal']=verified_prefix_crossings
    assert verified_prefix_crossings==0
    report['source_linked_by_label']=dict(Counter(rows[i]['label'] for i in linked))
    report['file_linked_by_label']=dict(Counter(rows[i]['label'] for i in linked if any(x['source_file_hash_id'] for x in matches[i])))
    report['unresolved_by_label']=dict(Counter(rows[i]['label'] for i in range(len(rows)) if not any(x['source_file_hash_id'] for x in matches.get(i,[]))))
    for token,owner in owners.items():
        if token.startswith('file:'):
            splits={assignments[i] for i,links in matches.items() if any('file:'+l['source_file_hash_id']==token for l in links if l['source_file_hash_id'])}
            report['source_file_cross_split_after_proposal']+=len(splits)>1
    assert report['normalized_hash_cross_split_after_proposal']==0
    assert report['source_file_cross_split_after_proposal']==0
    dump('manifests/csid_conversation_groups.json',{'summary':report,'families':publicgroups})
    dump('private/csid_source_matches_v2.json',private)
    dump('results/csid_grouping_v2_summary.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
