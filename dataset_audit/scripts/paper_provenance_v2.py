"""Text-only provenance review of the official paper; no training annotation."""
from common import ROOT,dump
from acquire import fetch,save
import re
from pypdf import PdfReader
dest=ROOT/'raw'/'papers'/'2026.eacl-industry.2.pdf'
save(dest,fetch('https://aclanthology.org/2026.eacl-industry.2.pdf'))
reader=PdfReader(dest);matches=[]
for i,page in enumerate(reader.pages):
    text=page.extract_text()
    if any(w in text.lower() for w in ['csid','annotation','next utterance','law&order','law & order']):
        matches.append({'page':i+1,'text':text})
dump('private/scriptmind_paper_extract_v2.json',matches)
print('Paper pages',len(reader.pages),'relevant pages',[r['page'] for r in matches])
for p in matches:
    lines=p['text'].splitlines()
    for j,line in enumerate(lines):
        if any(w in line.lower() for w in ['annotat','gpt-4','gemini','csid construct','next utterance','law&order','law & order']):
            print('PAGE',p['page'],' / '.join(lines[max(0,j-2):j+5]))
