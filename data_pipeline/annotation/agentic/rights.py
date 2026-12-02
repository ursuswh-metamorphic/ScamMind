"""Recheck public terms locally; no dataset text is uploaded by this module."""
import hashlib
import json
import urllib.request
from pathlib import Path
from data_pipeline.config import ROOT

ICFD_TERMS='https://raw.githubusercontent.com/SPELLAILab/ICFD-31k/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md'


def review(cfg):
    private=Path(cfg['_private']);private.mkdir(parents=True,exist_ok=True)
    try:
        with urllib.request.urlopen(ICFD_TERMS,timeout=30) as response:terms=response.read()
        (private/'ICFD_LICENSE_DATA.txt').write_bytes(terms)
        retrieval='VERIFIED_PINNED_PUBLIC_TERMS'
    except Exception:
        cached=private/'ICFD_LICENSE_DATA.txt'
        terms=cached.read_bytes() if cached.exists() else b''
        retrieval='CACHED_TERMS_OFFLINE' if terms else 'TERMS_UNAVAILABLE'
    text=terms.decode('utf-8').casefold()
    card=ROOT/'dataset_audit/raw/DS02_full/README.md'
    cardtext=card.read_text('utf-8').casefold()
    allowed=(all(p in text for p in ['defensive research','development and evaluation of defensive ai systems',
                'personally identifiable information are synthetic'])
             and 'defensive research and education only' in cardtext)
    vi=ROOT/'dataset_audit/raw/DT01/Readme.MD'
    vi_text=vi.read_text('utf-8')
    # Verify the current public README as well; a changed/unknown release never silently clears the pinned snapshot.
    vi_meta=json.loads((ROOT/'dataset_audit/raw/DT01/_metadata.json').read_text('utf-8'))
    live_status='UNVERIFIED'
    try:
        url='https://raw.githubusercontent.com/'+vi_meta['repo']+'/main/Readme.MD'
        live=urllib.request.urlopen(url,timeout=20).read()
        (private/'ViScamDial_current_README.txt').write_bytes(live)
        live_status='PEER_REVIEW_ONLY' if b'anonymous peer review only' in live.lower() else 'TERMS_CHANGED_REQUIRES_SNAPSHOT_RIGHTS_REVIEW'
    except Exception:live_status='CURRENT_ACCESS_UNVERIFIED'
    out={
      'scope':'Noncommercial defensive research review of deidentified observed snapshots in Codex; no training/deployment/output-rights approval',
      'ICFD':{'review':'PERMITTED_DEFENSIVE_RESEARCH' if allowed else 'BLOCKED_TERMS_UNVERIFIED',
              'terms_retrieval':retrieval,
              'external_processing':'CONDITIONAL_DEIDENTIFIED_RESEARCH' if allowed else 'BLOCKED',
              'evidence_url':ICFD_TERMS,'terms_sha256':hashlib.sha256(terms).hexdigest(),
              'release_card_sha256':hashlib.sha256(card.read_bytes()).hexdigest(),
              'interpretation':'Published scope permits defensive research; user explicitly requested Codex review of verified eligible snapshots. No blanket grant for commercial deployment, redistribution or model training. External eligibility additionally requires the narrow payload privacy certificate.'},
      'CSID':{'review':'BLOCKED_ARCHIVE_RIGHTS_UNRESOLVED','external_processing':'BLOCKED',
              'evidence':'dataset_audit/reports/LICENSE_AND_PRIVACY.md; CSID.zip has no verified data license; a related source repository cannot license this archive'},
      'ViScamDial':{'review':'BLOCKED_PEER_REVIEW_ONLY' if 'anonymous peer review only' in vi_text.casefold() else 'BLOCKED_TERMS_UNVERIFIED',
                    'external_processing':'BLOCKED','current_public_terms':live_status,
                    'snapshot_revision':vi_meta['revision'],'terms_sha256':hashlib.sha256(vi.read_bytes()).hexdigest(),
                    'evidence_url':'https://github.com/'+vi_meta['repo']+'/blob/'+vi_meta['revision']+'/Readme.MD'},
      'output_training_permission':'UNCONFIRMED_DO_NOT_EXPORT'}
    (ROOT/'data_pipeline/results/agentic_dataset_rights.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    return out


def verified_scope(cfg,source):
    if '_verified_scopes' in cfg:return cfg['_verified_scopes'].get(source,False)
    if source!='ICFD' or not cfg.get('automatic_terms_review',False):return False
    path=ROOT/'data_pipeline/results/agentic_dataset_rights.json'
    if not path.exists():return False
    evidence=json.loads(path.read_text('utf-8'))
    terms=Path(cfg['_private'])/'ICFD_LICENSE_DATA.txt'
    return (terms.exists() and hashlib.sha256(terms.read_bytes()).hexdigest()==evidence['ICFD'].get('terms_sha256')
            and evidence['ICFD']['external_processing']=='CONDITIONAL_DEIDENTIFIED_RESEARCH')
