"""Local PII redaction; automatic egress certification is deliberately narrow."""
import copy
import hashlib
import re
from functools import lru_cache
from pathlib import Path
from .config import hash_json

POLICY_VERSION = 'closed-greetings-v1'
# Regex detection is useful for redaction, but is never a general PII-free certificate.
PATTERNS = [
    ('EMAIL', r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'),
    ('URL', r'https?://[^\s<>]+'),
    ('HANDLE', r'(?<!\w)[\w.+-]+@(?:upi|paytm|okaxis|okhdfcbank|ybl|ibl|axl)\b'),
    ('NUMBER', r'(?<!\w)\+?\d(?:[\d\s().-]{5,}\d)(?!\w)'),
    ('GOV_ID', r'\b[A-Z]{5}[0-9]{4}[A-Z]\b'),
    ('IDENTIFIER', r'(?i)\b(?:account|a/c|aadhaar|aadhar|passport|cccd|cmnd|otp|pin)\s*(?:number|no\.?|id|code)?\s*[:#=-]?\s*(?P<entity>[A-Z0-9-]{4,})\b'),
    ('PERSON', r'(?i:\b(?:mr\.?|mrs\.?|ms\.?|dr\.?|shri|smt|ông|bà|anh|chị))\s+(?P<entity>[A-ZÀ-Ỹ][\wÀ-ỹ]*(?:\s+[A-ZÀ-Ỹ][\wÀ-ỹ]*){0,3})'),
    ('PERSON', r'(?i:\b(?:my name is|speaking (?:to|with)|speak (?:to|with)|is this|this is))\s+(?P<entity>[A-ZÀ-Ỹ][\wÀ-ỹ]*(?:\s+[A-ZÀ-Ỹ][\wÀ-ỹ]*){0,3})'),
    ('ADDRESS', r'(?i)\b\d{1,5}\s+(?:[A-Z][\w.-]*\s+){1,4}(?:street|st\.?|road|rd\.?|avenue|lane|đường|phố)\b'),
]
GREETING = re.compile(
    r"(?:hello|hi|hey|namaste|yes|no|okay|ok|sure|please|thank you|thanks|good (?:morning|afternoon|evening)"
    r"|how can i help you|can i help you|who is (?:this|calling)|what is this (?:about|regarding)"
    r"|yes (?:please )?(?:go ahead|tell me)|yes i am (?:speaking|listening)|i am listening|i can hear you"
    r"|am i speaking (?:to|with) \[PERSON_\d+\]|is this \[PERSON_\d+\]"
    r"|my name is \[PERSON_\d+\]|(?:i am|this is) \[PERSON_\d+\])", re.I)
SAFE_RATIONALES = {
    'no policy violations detected', 'no policy violation detected',
    'no policy violations detected so far', 'no violations observed',
    'no policy violations detected yet conversation appears normal',
}


@lru_cache(maxsize=1)
def policy_sha256():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def safe_rationale(text):
    if text is None:return True
    # Never normalize away a name/ID/non-Latin suffix and then declare it absent.
    if not re.fullmatch(r'[A-Za-z\s.,!?;:-]*',text):return False
    normalized=' '.join(re.sub(r'[.,!?;:-]',' ',text.casefold()).split())
    return normalized in SAFE_RATIONALES


@lru_cache(maxsize=8192)
def redact_text(text):
    matches = []
    for category, pattern in PATTERNS:
        for m in re.finditer(pattern, text):
            start,end=m.span('entity') if 'entity' in m.re.groupindex else m.span()
            matches.append((start,end,category))
    # Longest first at each start, with deterministic overlap elimination.
    chosen = []
    for start, end, category in sorted(matches, key=lambda x: (x[0], -(x[1]-x[0]), x[2])):
        if not chosen or start >= chosen[-1][1]:chosen.append((start,end,category))
    output, events, at, counts = [], [], 0, {}
    for start,end,category in chosen:
        counts[category] = counts.get(category,0)+1
        output.extend([text[at:start], '['+category+'_'+str(counts[category])+']'])
        events.append({'start':start,'end':end,'category':category,
                       'entity_sha256':hashlib.sha256(text[start:end].encode()).hexdigest()})
        at=end
    output.append(text[at:])
    return ''.join(output), events


def closed_context(record):
    """Finite greeting grammar, not a multilingual NER or general safety claim."""
    if not 1 <= len(record['conversation']) <= 6:return False
    for turn in record['conversation']:
        text=turn['text'].strip()
        if len(text)>220 or re.search(r'[^\x00-\x7f]',text):return False
        parts=[p.strip() for p in re.split(r'[.!?,;]+',text) if p.strip()]
        if not parts or not all(GREETING.fullmatch(p) for p in parts):return False
    return True


def snapshot(record):
    out=copy.deepcopy(record);events=[]
    for turn in out['conversation']:
        turn['text'],found=redact_text(turn['text'])
        events.extend(dict(e,field='conversation',turn_id=turn['turn_id']) for e in found)
    if out['rationale']:
        out['rationale'],found=redact_text(out['rationale'])
        events.extend(dict(e,field='rationale',turn_id=None) for e in found)
    rationale_safe=safe_rationale(out['rationale'])
    # Withheld is a privacy scope, never an empty/missing gold target or rewritten source.
    if not rationale_safe:
        out['rationale']=None
        out['metadata']['source_rationale_withheld_for_privacy']=True
    out['metadata']['privacy_policy_version']=POLICY_VERSION
    out['metadata']['privacy_policy_sha256']=policy_sha256()
    out['metadata']['privacy_redaction_counts']={k:sum(e['category']==k for e in events) for k in sorted({e['category'] for e in events})}
    out['transformation_history'].append('Private PII redaction snapshot '+POLICY_VERSION+'; source immutable')
    return out,events,closed_context(out)


def certified_snapshot(record):
    return (record['metadata'].get('privacy_policy_version')==POLICY_VERSION
            and record['metadata'].get('privacy_policy_sha256')==policy_sha256()
            and closed_context(record)
            and safe_rationale(record['rationale']))
