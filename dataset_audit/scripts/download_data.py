from acquire import *
import urllib.parse
def wanted(k,p):
    if k=='DB03':return p.endswith(('.json','.csv','.py'))
    if k=='DT01':return (p.startswith('Data Generate_subset_200/') or p.startswith('Translation&Localization/')) and p.endswith(('.json','.csv','.py'))
    if k=='DT03':return p.endswith(('.csv','.py','.txt','.gitattributes'))
    if k=='DT02':return p.endswith('.json')
    if k=='DB04':return p.startswith('data/') and p.endswith('.parquet')
    if k=='DS02_repo':return p.startswith('examples/') and p.endswith('.json')
    return False
def one(job):
    k,m,f=job;p=f['path'];dest=ROOT/'raw'/k/p
    if dest.exists():return
    repo=m['repo'];rev=m['revision'];q=urllib.parse.quote(p)
    url=f'https://raw.githubusercontent.com/{repo}/{rev}/{q}' if m['kind']=='github' else f'https://huggingface.co/datasets/{repo}/resolve/{rev}/{q}'
    try:
        data=fetch(url)
        if data.startswith(b'version https://git-lfs.github.com/spec/v1'):
            save(ROOT/'private'/'lfs_pointers'/k/p,data)
            data=fetch(f'https://media.githubusercontent.com/media/{repo}/{rev}/{q}')
            if data.startswith(b'version https://git-lfs'):raise ValueError('Unresolved LFS pointer')
        save(dest,data);print(k,p,len(data),flush=True)
    except Exception as e:print('ERROR',k,p,str(e),flush=True)
if __name__=='__main__':
    jobs=[]
    for k in ['DB03','DT01','DT02','DT03','DB04','DS02_repo']:
        m=json.loads((ROOT/'raw'/k/'_metadata.json').read_text('utf-8'))
        jobs.extend((k,m,f) for f in m['files'] if wanted(k,f['path']))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(one,jobs))
