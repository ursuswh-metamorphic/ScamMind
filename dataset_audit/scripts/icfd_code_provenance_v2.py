from common import ROOT,read,dump
from acquire import fetch,save
import urllib.parse
m=read(ROOT/'raw'/'DS02_repo'/'_metadata.json');paths=['src/core/combination_generator.py','src/generators/chunk_expander.py','src/generators/conversation_generator.py','src/core/dataset_generator.py']
for p in paths:save(ROOT/'raw'/'DS02_code_v2'/p,fetch(f"https://raw.githubusercontent.com/{m['repo']}/{m['revision']}/{urllib.parse.quote(p)}"))
dump('results/icfd_code_provenance_v2.json',{'repo':m['repo'],'revision':m['revision'],'paths':paths,'purpose':'Interpret generator/chunk lineage; no source code executed'})
