import json,io
import zstandard
from data_pipeline.adapters.base import record
from data_pipeline.alignment.temporal import observe
from data_pipeline.config import digest
def records(root,config):
    audit=root/config['audit_dir'];meta=json.loads((audit/'results/icfd_download_v2.json').read_text('utf-8'));revision=meta['revision'];roles=config['roles']['ICFD']
    for path in sorted((audit/'raw/DS02_full/source_conversations').glob('*.zst')):
        with path.open('rb') as f,zstandard.ZstdDecompressor().stream_reader(f) as stream,io.TextIOWrapper(stream,encoding='utf-8') as lines:
            for line in lines:
                r=json.loads(line);m=r['release_metadata'];uid=m['conversation_uid'];rawturns=r['transcript'];family=digest(m['source_batch']+'|'+str(r['generation_metadata'].get('combination_key','')))
                annotations=r.get('chunk_level_analysis',r.get('chunk_level_analysis!',[]));alias='chunk_level_analysis' not in r
                for i,a in enumerate(annotations):
                    invalid_annotation=not isinstance(a,dict)
                    if invalid_annotation:a={}
                    observed,ts,flags=observe(rawturns,a.get('timestamp'))
                    if invalid_annotation:flags.append('INVALID_ANNOTATION_RECORD')
                    if alias:flags.append('CANONICAL_ALIAS_USED')
                    turns=[{'speaker':roles.get(t.get('speaker'),'unknown'),'text':t.get('text','')} for t in observed]
                    if any(t['speaker']=='unknown' for t in turns):flags.append('SPEAKER_ROLE_REVIEW')
                    future=' '.join(t.get('text','') for t in rawturns[len(observed):]) if not flags else None
                    yield record('ICFD',revision,uid+'#analysis:'+str(i),uid,family,'RELEASE_UID_AND_COMBINATION','en-hi','India',turns,a.get('verdict_at_chunk'),a.get('rationale_at_chunk'),'prefix',path.name+'#'+digest(uid)+':'+str(i),m['split'],ts,flags,{'source_final_label':r['final_verdict'],'case_type':r['scenario'].get('case_type',''),'_future_text':future,'t2_compatibility':'AUDIT_ONLY_GENERATIVE_PERMISSION_UNRESOLVED','observation_stage':'early' if len(observed)<len(rawturns)/3 else 'middle' if len(observed)<len(rawturns)*2/3 else 'late'})
