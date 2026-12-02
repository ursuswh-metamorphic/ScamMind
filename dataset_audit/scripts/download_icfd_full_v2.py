"""Download only after SDK authentication and gated release access are granted."""
from common import ROOT,read,dump
from huggingface_hub import HfApi,hf_hub_download
import hashlib
def main():
    state=read(ROOT/'results/icfd_access_v2.json')
    if state.get('authentication')!='LOGGED_IN' or state.get('release_summary_access')!='GRANTED':
        raise SystemExit('BLOCKED: run icfd_access_v2.py after user login/terms acceptance; no credentials printed')
    repo='rishia2220/icfd-31k';revision=state['revision'];info=HfApi().dataset_info(repo,revision=revision,files_metadata=True)
    chosen=[x for x in info.siblings if x.rfilename.startswith(('source_conversations/','streaming_chunks/')) or x.rfilename in ['README.md','LICENSE','LICENSE-DATA.md','release_summary.json','dataset_manifest.jsonl','checksums.sha256']]
    knownsize=sum(x.size or 0 for x in chosen)
    if knownsize>2*1024**3:raise SystemExit('BLOCKED: data exceeds 2 GiB acquisition budget; review streaming acquisition')
    files=[]
    for item in chosen:
        p=hf_hub_download(repo_id=repo,repo_type='dataset',filename=item.rfilename,revision=revision,local_dir=ROOT/'raw'/'DS02_full',cache_dir=ROOT/'.hf_cache')
        with open(p,'rb') as f:
            h=hashlib.sha256()
            for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        files.append({'path':item.rfilename,'bytes':__import__('os').path.getsize(p),'sha256':h.hexdigest()})
    dump('results/icfd_download_v2.json',{'revision':revision,'files':files,'status':'ACQUIRED_PROFILE_PENDING','credential_values_recorded':False})
    print('Acquired',len(files),'files; raw remains ignored; full profiling still required')
if __name__=='__main__':main()
