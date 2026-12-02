"""Known harmless inputs, isolated from dataset calibration and training."""
from data_pipeline.adapters.base import record
from .config import hash_json


def records():
    sentences = ['Cuộc họp bắt đầu vào sáng thứ hai.', 'Thư viện mở cửa lúc chín giờ.',
                 'Dự báo hôm nay có mưa nhẹ.', 'Lịch nghỉ của thư viện chưa được công bố.']
    out = []
    for i, text in enumerate(sentences):
        r = record('ICFD', 'harmless-agentic-fixture-v1', 'safe-fixture-' + str(i),
                   'safe-fixture-' + str(i), 'safe-fixture-family-' + str(i), 'FIXTURE_ONLY',
                   'vi', 'Test', [{'speaker': 'caller', 'text': text}], 'NO', None,
                   'prefix', 'harmless-fixture', 'train', 1)
        r['metadata']['fixture_only'] = True
        out.append(r)
    return out


def is_fixture(r):
    return hash_json(r) in {hash_json(x) for x in records()}
