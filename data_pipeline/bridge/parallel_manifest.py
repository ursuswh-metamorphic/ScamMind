from data_pipeline.quality.validators import eligible
def prepare(records,config):
    out=[]
    for name,plan in config['bridge'].items():
        approved=[r for r in records if r['source_dataset']==plan['source'] and eligible(r,config)];byfamily={r['family_id']:r for r in approved};chosen=sorted(byfamily)[:plan['pilot_families']]
        out.append({'derivative':name,'source':plan['source'],'planned_families':plan['pilot_families'],'approved_source_families':len(byfamily),'pilot_families':chosen,'status':'READY_FOR_BILINGUAL_REVIEW' if len(chosen)>=plan['pilot_families'] else 'BLOCKED','translated_records':0,'source_to_target':[{'source_sample_id':byfamily[f]['sample_id'],'target_sample_id':None,'family_id':f,'split':byfamily[f]['split'],'kind':'translated','allowed_fields':['conversation','defensive_rationale_if_approved'],'generative_targets_allowed':False} for f in chosen]})
    return out
