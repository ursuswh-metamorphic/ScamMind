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
      'scope':'Noncommercial defensive research annotation of verified synthetic ICFD observations in Codex; real personal data local only; no training/deployment/output-rights approval',
      'ICFD':{'review':'PERMITTED_DEFENSIVE_RESEARCH' if allowed else 'BLOCKED_TERMS_UNVERIFIED',
              'terms_retrieval':retrieval,
              'external_processing':'VERIFIED_SYNTHETIC_DEFENSIVE_RESEARCH' if allowed else 'BLOCKED',
              'evidence_url':ICFD_TERMS,'terms_sha256':hashlib.sha256(terms).hexdigest(),
              'release_card_sha256':hashlib.sha256(card.read_bytes()).hexdigest(),
              'interpretation':'Published terms declare all names, phone/account details and other PII synthetic, without real calls/victim data. User authorized defensive annotation of this release. Verify shard hashes and bind each outbound observation to the release. Real personal data overrides synthetic provenance and remains local. Local selection does not require a privacy manifest, redaction or closed grammar. No commercial deployment, redistribution or model-training grant is inferred.'},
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
            and evidence['ICFD']['external_processing'] in ['CONDITIONAL_DEIDENTIFIED_RESEARCH', 'VERIFIED_SYNTHETIC_DEFENSIVE_RESEARCH'])


def verify_synthetic_release(cfg):
    """Verify the existing downloaded release, without uploading dataset text."""
    if not verified_scope(cfg, 'ICFD'):
        raise ValueError('ICFD defensive research terms unverified')
    meta = json.loads((ROOT/'dataset_audit/results/icfd_download_v2.json').read_text('utf-8'))
    terms = Path(cfg['_private'])/'ICFD_LICENSE_DATA.txt'
    if hashlib.sha256(terms.read_bytes()).hexdigest() != '9d98599248b72fe34a1d3f148ff7f97001ce9aa29eb0d5f1e0534a26ca862e28':
        raise ValueError('Pinned synthetic data terms changed')
    checked = []
    for entry in meta['files']:
        if entry['path'] != 'README.md' and not entry['path'].startswith('source_conversations/'):
            continue
        path = ROOT/'dataset_audit/raw/DS02_full'/entry['path']
        if not path.is_relative_to(ROOT/'dataset_audit/raw/DS02_full'):
            raise ValueError('Invalid release path')
        if path.stat().st_size != entry['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError('Release checksum mismatch')
        checked.append(entry)
    if not any(x['path'].startswith('source_conversations/train-') for x in checked):
        raise ValueError('No verified train shards')
    release = {'verified': True, 'revision': meta['revision'], 'files_verified': len(checked),
               'bytes_verified': sum(x['bytes'] for x in checked),
               'terms_sha256': hashlib.sha256(terms.read_bytes()).hexdigest()}
    cfg['_synthetic_release'] = release
    return release


def certify_synthetic_records(cfg, records):
    """Reconstruct selected observations from checksum-verified source shards.

    This is a provenance binding, not a privacy/redaction manifest. No new data
    or model output is generated. Original labels/rationales stay out of prompts.
    """
    from data_pipeline.adapters.icfd import records as source_records
    from data_pipeline.config import load as etsa_config
    from .permissions import clearance_digest, real_personal_data
    verify_synthetic_release(cfg)
    expected = {r['sample_id']: r for r in records if r['source_dataset'] == 'ICFD'}
    matched = {}
    for source in source_records(ROOT, etsa_config()):
        sid = source['sample_id']
        if sid in expected:
            r = expected[sid]
            if (clearance_digest(source) != clearance_digest(r)
                    or any(source[k] != r[k] for k in ['family_id', 'split', 'source_reference'])):
                raise ValueError('Canonical observation differs from synthetic release')
            if not real_personal_data(r):
                matched[sid] = clearance_digest(r)
    cfg['_synthetic_payloads'] = matched
    return {'selected_observations_verified': len(matched), 'real_personal_data_local_only': sum(real_personal_data(r) for r in expected.values())}
