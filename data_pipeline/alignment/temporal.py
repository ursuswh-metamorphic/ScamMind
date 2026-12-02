import math
def number(value):
    try:
        n=float(value);return n if math.isfinite(n) else None
    except (TypeError,ValueError):return None
def observe(turns,timestamp):
    ts=number(timestamp);ends=[number(t.get('timestamp_end')) for t in turns];flags=[]
    if ts is None:return [],None,['INVALID_TIMESTAMP']
    if any(t is None for t in ends):flags.append('INVALID_SOURCE_TIMESTAMP')
    valid=[t for t in ends if t is not None]
    if any(a>b for a,b in zip(valid,valid[1:])):flags.append('UNORDERED_SOURCE')
    # Never select later turns from an unordered transcript to fabricate a prefix.
    if flags:return [],ts,flags
    observed=[]
    for t,end in zip(turns,ends):
        if end>ts:break
        observed.append(t)
    if not observed:flags.append('EMPTY_OBSERVATION')
    if ends and ts>ends[-1]:flags.append('ANNOTATION_AFTER_CALL')
    return observed,ts,flags
