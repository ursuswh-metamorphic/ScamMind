"""Download public, author-linked data archive; never execute archive contents."""
from common import ROOT,dump
import urllib.request,urllib.parse,html,re,hashlib,zipfile
def main():
    page=(ROOT/'private'/'source_probe'/'drive_first64k.bin').read_text('utf-8')
    fields={html.unescape(k):html.unescape(v) for k,v in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"',page)}
    if fields.get('id')!='16RTs00zWr1H8vFOU0Wgt0IklXAoDyXNN':raise ValueError('Unexpected public file id')
    dest=ROOT/'raw'/'DS01_source'/'LawAndOrder_Dataset.zip';dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        url='https://drive.usercontent.google.com/download?'+urllib.parse.urlencode(fields)
        tmp=dest.with_suffix('.part')
        with urllib.request.urlopen(url,timeout=90) as r,tmp.open('wb') as f:
            size=0
            for chunk in iter(lambda:r.read(1024*1024),b''):
                size+=len(chunk)
                if size>512*1024*1024:raise ValueError('Public archive exceeds 512 MiB audit budget')
                f.write(chunk)
        if not zipfile.is_zipfile(tmp):raise ValueError('Response is not a data ZIP')
        tmp.rename(dest)
    h=hashlib.sha256()
    with dest.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    z=zipfile.ZipFile(dest);items=[{'path':x.filename,'bytes':x.file_size} for x in z.infolist()]
    dump('results/laworder_archive_inventory_v2.json',{'public_url':'https://drive.google.com/file/d/16RTs00zWr1H8vFOU0Wgt0IklXAoDyXNN/view','archive_bytes':dest.stat().st_size,'sha256':h.hexdigest(),'files':items,'safety':'Data inspected via zipfile; archive contents never executed'})
    print('Archive verified',dest.stat().st_size,'bytes; entries',len(items))
    print(items)
if __name__=='__main__':main()
