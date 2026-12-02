import json,zlib
def pack(record):return zlib.compress(json.dumps(record,ensure_ascii=False).encode('utf-8'))
def unpack(payload):return json.loads(zlib.decompress(payload)) if isinstance(payload,bytes) else json.loads(payload)
