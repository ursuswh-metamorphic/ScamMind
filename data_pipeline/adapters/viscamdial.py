import json
from data_pipeline.adapters.base import record
from data_pipeline.config import digest
def records(root,config):
    audit=root/config['audit_dir'];revision=json.loads((audit/'raw/DT01/_metadata.json').read_text('utf-8'))['revision'];roles=config['roles']['ViScamDial']
    for path in sorted((audit/'raw/DT01/Data Generate_subset_200').glob('conv*.json')):
        r=json.loads(path.read_text('utf-8'));uid=r['conversation_id'];history=r['history'];label=r['outcome'];flags=[]
        if (label=='scam')!=r['caller_card']['is_scam']:flags.append('LABEL_SOURCE_CONFLICT')
        indices=[i for i,t in enumerate(history) if i>0 and t.get('role')=='caller'] if label=='scam' else [len(history)]
        for i in indices:
            turns=[{'speaker':roles.get(t.get('role'),'unknown'),'text':t.get('text','')} for t in history[:i]]
            yield record('ViScamDial',revision,uid+'#boundary:'+str(i),uid,digest('ViScamDial|'+uid),'SOURCE_GENERATED_ID_ONLY','vi','Vietnam',turns,label,None,'prefix' if label=='scam' else 'conversation',path.name+'#boundary:'+str(i),flags=flags.copy()+['VIETNAMESE_NATURALNESS_REVIEW','SYNTHETIC_PROVENANCE_REVIEW'],metadata={'t2_compatibility':'OBSERVED_PAIR_NOT_EXPORTED','phase_tactic_available':any('current_phase' in t or 'tactic_hint' in t for t in history[:i]),'observation_stage':'early' if i<len(history)/3 else 'middle' if i<len(history)*2/3 else 'late'})
