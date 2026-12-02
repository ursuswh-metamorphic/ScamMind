from acquire import *
meta=json.loads(fetch('https://huggingface.co/api/models/Qwen/Qwen2.5-3B-Instruct'))
rev=meta['sha'];dest=ROOT/'raw'/'tokenizer'
save(dest/'metadata.json',json.dumps({'repo':'Qwen/Qwen2.5-3B-Instruct','revision':rev,'purpose':'audit token lengths only; not model selection'}).encode())
save(dest/'tokenizer.json',fetch(f'https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/resolve/{rev}/tokenizer.json'))
print(rev)
