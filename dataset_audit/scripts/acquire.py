"""Public metadata acquisition; never authenticates or accepts gated conditions."""
import json, urllib.request, urllib.error, pathlib, hashlib, concurrent.futures
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCES={'DS01':('github','Heedou/policingai'),'DS02':('hf','rishia2220/icfd-31k'),'DB03':('github','hoangvt2501/data_scam'),'DB04':('hf','shaw/scambench-training'),'DT01':('github','Anonymous-Submission-xyz123/ViScamDial_Submission_ARR2026'),'DT02':('hf','adamtc/scam_dialogues'),'DT03':('github','TramGiaNguyen/PhoFraudDetect'),'REF01':('hf','Shouninger/ScamBench'),'DS02_repo':('github','SPELLAILab/ICFD-31k')}
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'ScriptMind-dataset-audit'}),timeout=60) as r:return r.read()
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():path.write_bytes(data)
def acquire(item):
    key,(kind,repo)=item; dest=ROOT/'raw'/key; dest.mkdir(parents=True,exist_ok=True)
    try:
        if kind=='github':
            meta=json.loads(fetch('https://api.github.com/repos/'+repo)); branch=meta['default_branch']
            commit=json.loads(fetch(f'https://api.github.com/repos/{repo}/commits/{branch}'))['sha']
            tree=json.loads(fetch(f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1'))
            files=[x for x in tree['tree'] if x['type']=='blob']
        else:
            meta=json.loads(fetch('https://huggingface.co/api/datasets/'+repo));commit=meta['sha'];files=[{'path':x['rfilename']} for x in meta.get('siblings',[])]
        save(dest/'_metadata.json',json.dumps({'repo':repo,'kind':kind,'revision':commit,'metadata':meta,'files':files},ensure_ascii=False,indent=2).encode())
        for f in files:
            p=f['path']; low=p.lower()
            if any(s in low for s in ['readme','license','manifest','release_summary','checksums']) and f.get('size',0)<2000000:
                url=f'https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(p)}' if kind=='github' else f'https://huggingface.co/datasets/{repo}/resolve/{commit}/{urllib.parse.quote(p)}'
                try:save(dest/p,fetch(url))
                except Exception as e: print(key,p,type(e).__name__,str(e)[:90],flush=True)
        print(key,commit,'files',len(files),flush=True)
    except Exception as e: print(key,'ERROR',str(e),flush=True);save(dest/'_error.json',json.dumps({'error':str(e)}).encode())
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(acquire,SOURCES.items()))
