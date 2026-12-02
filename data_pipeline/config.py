from pathlib import Path
import hashlib,json,yaml
ROOT=Path(__file__).resolve().parents[1]
def load(path=None):
    path=Path(path or ROOT/'data_pipeline/configs/etsa.yaml').resolve()
    cfg=yaml.safe_load(path.read_text('utf-8'));cfg['_config_path']=str(path)
    for key in ['label_mapping','quality_gates','sampling']:
        cfg[key]=yaml.safe_load((path.parent/cfg[key]).read_text('utf-8'))
    assert abs(sum(cfg['splits'].values())-1)<1e-9
    assert 0<=cfg['sampling']['double_annotation_fraction']<=1
    cfg['_fingerprint']=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest()
    return cfg
def digest(value):return hashlib.sha256(value.encode('utf-8')).hexdigest()
def norm(text):
    import re,unicodedata
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',text).casefold()).strip()
