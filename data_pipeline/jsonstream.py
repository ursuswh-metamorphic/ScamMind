"""Bounded stdlib reader for a top-level JSON object of records."""
import json
def object_items(stream):
    decoder=json.JSONDecoder();buffer='';eof=False
    def fill():
        nonlocal buffer,eof
        text=stream.read(65536)
        if not text:eof=True
        buffer+=text
        if len(buffer)>16777216:raise ValueError('Individual JSON record exceeds streaming budget')
    def char():
        nonlocal buffer
        while True:
            buffer=buffer.lstrip()
            if buffer:return buffer[0]
            if eof:raise ValueError('Unexpected end of JSON object')
            fill()
    def value():
        nonlocal buffer
        char()
        while True:
            try:
                item,end=decoder.raw_decode(buffer);buffer=buffer[end:];return item
            except json.JSONDecodeError:
                if eof:raise
                fill()
    def consume(expected):
        nonlocal buffer
        if char()!=expected:raise ValueError('Invalid JSON object delimiter')
        buffer=buffer[1:]
    consume('{')
    if char()=='}':consume('}');return
    while True:
        key=value();consume(':');item=value();yield key,item
        if char()=='}':consume('}');break
        consume(',')
