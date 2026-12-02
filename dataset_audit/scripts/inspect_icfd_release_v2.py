"""Discover downloaded full-release schema without exporting text or annotations."""
from common import *
import io
def shape(v,depth=0):
    if depth>=4:return type(v).__name__
    if isinstance(v,dict):return {k:shape(x,depth+1) for k,x in v.items()}
    if isinstance(v,list):return {'type':'list','first_type':shape(v[0],depth+1) if v else None}
    return type(v).__name__
def main():
    state=read(ROOT/'results/icfd_access_v2.json')
    if state.get('release_summary_access')!='GRANTED':raise SystemExit('BLOCKED: no verified gated access; nothing inspected')
    base=ROOT/'raw'/'DS02_full';output={'revision':state['revision'],'file_schemas':[]}
    for name in ['release_summary.json','dataset_manifest.jsonl']:
        p=base/name
        if p.exists():
            with p.open(encoding='utf-8') as f:r=json.load(f) if name.endswith('.json') else json.loads(next(f))
            output['file_schemas'].append({'path':name,'shape':shape(r)})
    import zstandard
    source=next(iter(sorted((base/'source_conversations').glob('*.jsonl.zst'))),None)
    if source:
        with source.open('rb') as compressed,zstandard.ZstdDecompressor().stream_reader(compressed) as stream,io.TextIOWrapper(stream,encoding='utf-8') as text:
            first=json.loads(next(text));output['file_schemas'].append({'path':source.relative_to(base).as_posix(),'shape':shape(first)})
    import pyarrow.parquet as pq
    chunk=next(iter(sorted((base/'streaming_chunks').glob('*.parquet'))),None)
    if chunk:
        f=pq.ParquetFile(chunk);output['file_schemas'].append({'path':chunk.relative_to(base).as_posix(),'parquet_schema':str(f.schema_arrow),'first_record_shape':shape(next(f.iter_batches(batch_size=1)).to_pylist()[0])})
    dump('results/icfd_full_schema_v2.json',output);print(json.dumps(output,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
