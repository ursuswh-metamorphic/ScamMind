import json,zipfile,io
from data_pipeline.jsonstream import object_items
from data_pipeline.adapters.base import record
def records(root,config):
    audit=root/config['audit_dir'];groups=json.loads((audit/'manifests/csid_conversation_groups.json').read_text('utf-8'));index={ref:g for g in groups['families'] for ref in g['record_refs']}
    with zipfile.ZipFile(root/config['csid_zip']) as z:
        for name in sorted(z.namelist()):
            with z.open(name) as f,io.TextIOWrapper(f,encoding='utf-8') as stream:
                for key,r in object_items(stream):
                    ref='DS01:'+name+'#'+key;g=index[ref];out=r['output']
                    yield record('CSID',groups['summary']['raw_sha256'],name+'#'+key,key,g['family_id'],g['confidence'],'ko','Korea',[{'speaker':'unsegmented','text':r['conversation']}],out.get('label'),out.get('rationale'),'prefix',ref,g['proposed_split'],flags=['SPEAKER_SEGMENTATION_UNVERIFIED']+([] if g['source_file_hash_ids'] else ['ORIGINAL_CALL_LINEAGE_UNRESOLVED']),metadata={'t2_compatibility':'EXISTING_FIELD_ONLY_PERMISSION_BLOCKED','source_type':r.get('source'),'observation_stage':'unknown'})
