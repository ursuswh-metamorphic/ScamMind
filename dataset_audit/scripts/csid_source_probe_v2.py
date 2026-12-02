"""Inspect only public source/code metadata for CSID lineage recovery."""
from common import ROOT,dump,read
from acquire import fetch,save
import urllib.request,urllib.parse,json
def main():
    m=read(ROOT/'raw'/'DS01'/'_metadata.json');repo=m['repo'];rev=m['revision'];paths=['laworder/dataset.py','laworder/train_test_split.py','English Sample Data/FRAUDULENT_SCENARIO_COMPLETION.json','English Sample Data/FRAUDULENT_INTENTION_INTERPRETATION.json']
    for p in paths:
        save(ROOT/'raw'/'DS01_source'/p,fetch(f'https://raw.githubusercontent.com/{repo}/{rev}/{urllib.parse.quote(p)}'))
    result={'repository':repo,'revision':rev,'checked_paths':paths,'repository_license_statement':'README: CC BY-NC 4.0; not proof of CSID archive derivation','original_archive_id':'16RTs00zWr1H8vFOU0Wgt0IklXAoDyXNN'}
    url='https://drive.usercontent.google.com/download?id=16RTs00zWr1H8vFOU0Wgt0IklXAoDyXNN&export=download'
    try:
        req=urllib.request.Request(url,headers={'Range':'bytes=0-65535'})
        with urllib.request.urlopen(req,timeout=45) as r:
            data=r.read(65536);result.update({'public_drive_status':r.status,'content_type':r.headers.get('Content-Type'),'content_length':r.headers.get('Content-Length'),'content_range':r.headers.get('Content-Range'),'is_zip':data.startswith(b'PK\x03\x04')})
            save(ROOT/'private'/'source_probe'/'drive_first64k.bin',data)
    except Exception as e:result.update({'public_drive_error_type':type(e).__name__,'public_drive_http_status':getattr(e,'code',None)})
    dump('results/csid_source_probe_v2.json',result);print(json.dumps(result))
if __name__=='__main__':main()
