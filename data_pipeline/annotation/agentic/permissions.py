import json
import re
from pathlib import Path
from data_pipeline.config import ROOT
from .config import hash_json
from .fixtures import is_fixture
from .privacy import certified_snapshot, POLICY_VERSION
from .rights import verified_scope


def real_personal_data(r):
    """Explicit evidence beats a synthetic release declaration; regex is not provenance."""
    meta = r.get('metadata', {})
    return (any(meta.get(k) is True for k in ['contains_real_pii', 'real_pii_confirmed', 'real_personal_data'])
            or bool(set(r.get('quality_flags', [])) & {'REAL_PII_CONFIRMED', 'REAL_PERSONAL_DATA'})
            or r.get('privacy_status') in ['REAL_PII_CONFIRMED', 'REAL_PERSONAL_DATA'])


def observed(r):
    return {'sample_id': r['sample_id'], 'conversation': r['conversation'],
            'observation_boundary': r['observation_boundary']}


def clearance_digest(r):
    # Includes every source text field that can be sent during independent review.
    return hash_json({'observed': observed(r), 'original_rationale': r['rationale'],
                      'source_revision': r['source_revision']})


def privacy_flags(text):
    patterns = {'EMAIL': r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',
                'LONG_NUMBER': r'(?<!\w)\+?\d(?:[\d\s().-]{5,}\d)(?!\w)',
                'URL': r'https?://\S+',
                'CREDENTIAL_PATTERN': r'(?:hf_|ghp_|sk-proj-)[A-Za-z0-9_-]{20,}'}
    return [name for name, pattern in patterns.items() if re.search(pattern, text)]


def read_clearances(cfg):
    path = (ROOT / cfg['clearance_manifest']).resolve()
    if not path.is_relative_to((ROOT / 'data_pipeline/private').resolve()):
        raise ValueError('Clearances must remain private')
    data = json.loads(path.read_text('utf-8')) if path.exists() else {'records':[]}
    rows = data.get('records', [])
    if len({x['sample_id'] for x in rows}) != len(rows):
        raise ValueError('Duplicate clearance IDs')
    human={x['sample_id']:x for x in rows}
    auto=Path(cfg['_private'])/'automatic_clearances.json'
    automated=json.loads(auto.read_text('utf-8')).get('records',[]) if auto.exists() else []
    if len(automated)!=len({r['sample_id'] for r in automated}):raise ValueError('Duplicate automatic clearance IDs')
    return {**{r['sample_id']:r for r in automated},**human}


def blockers(r, cfg, external, clearances, phase):
    if phase == 'smoke' and is_fixture(r):
        return []
    reasons = []
    if r['split'] != 'train':
        reasons.append('NOT_TRAIN_FAMILY')
    permission = cfg['permissions'].get(r['source_dataset'], {})
    if not permission.get('review'):
        reasons.append('SOURCE_REVIEW_PERMISSION')
    mode=permission.get('external_processing',False)
    scope=bool(external and mode in ['conditional_verified_terms', 'verified_synthetic_release']
               and permission.get('evidence_reference') and verified_scope(cfg,r['source_dataset']))
    if external and not scope and (mode is not True or not permission.get('evidence_reference')):
        reasons.append('EXTERNAL_PROCESSING_PERMISSION_UNCONFIRMED')
    if not r['conversation']:
        reasons.append('EMPTY_OBSERVATION')
    if any(x in r['quality_flags'] for x in ['INVALID_TIMESTAMP', 'INVALID_SOURCE_TIMESTAMP', 'UNORDERED_SOURCE']):
        reasons.append('INVALID_TEMPORAL_CONTEXT')
    # Structural quality applies locally too; no privacy/closed-grammar gate.
    # Synthetic diagnostics may still inspect contaminated inputs explicitly.
    if phase not in ['smoke', 'quality_diagnostics']:
        from data_pipeline.quality.cleaning import assess
        cleaning = assess(r)
        if cleaning['status'] != 'CLEAN':
            reasons.extend('QUALITY_'+flag for flag in cleaning['flags'])
    if external:
        if real_personal_data(r):
            return reasons + ['REAL_PERSONAL_DATA_LOCAL_ONLY']
        if mode == 'verified_synthetic_release':
            release = cfg.get('_synthetic_release', {})
            bound = cfg.get('_synthetic_payloads', {}).get(r['sample_id'])
            if not (scope and r['source_dataset'] == 'ICFD' and release.get('verified')
                    and release.get('revision') == r['source_revision']):
                reasons.append('SYNTHETIC_RELEASE_NOT_VERIFIED')
            if bound != clearance_digest(r):
                reasons.append('SYNTHETIC_SOURCE_PAYLOAD_MISMATCH')
            # Names/numbers in this verified release are declared synthetic by its
            # authors. No redaction certificate or closed grammar is required.
            return reasons
        grant = clearances.get(r['sample_id'], {})
        required = ['privacy_reviewer', 'reviewed_at', 'evidence_reference']
        automated=(scope and grant.get('status')=='AUTOMATED_CLOSED_CONTEXT_CLEARED'
                   and grant.get('policy_version')==POLICY_VERSION and certified_snapshot(r)
                   and grant.get('policy_sha256')==r['metadata'].get('privacy_policy_sha256')
                   and grant.get('payload_sha256')==clearance_digest(r) and grant.get('provider')=='codex'
                   and grant.get('evidence_reference') and grant.get('allowed_tasks')==['blind_label_review','defensive_rationale_proposal'])
        if not automated and (grant.get('payload_sha256') != clearance_digest(r)
                or grant.get('provider') != 'codex'
                or grant.get('status') != 'HUMAN_REDACTION_CLEARED'
                or not all(grant.get(k) for k in required)):
            reasons.append('NO_PAYLOAD_SPECIFIC_PII_CLEARANCE')
        if privacy_flags(json.dumps(observed(r), ensure_ascii=False) + (r['rationale'] or '')):
            reasons.append('IDENTIFIER_PATTERN_REMAINS')
    return reasons
