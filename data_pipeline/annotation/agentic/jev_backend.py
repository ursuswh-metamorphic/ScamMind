"""Official TypeSafe decision API; no generated text or paid-provider fallback."""
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
import datetime
import email.utils
from dataclasses import dataclass,field
from pathlib import Path
from .provider import ProviderError,Result
from .validators import strict_json

ENDPOINT='https://api.typesafe.ai/v1/systemone'


@dataclass
class Settings:
    key:str=field(repr=False)
    model:str='jev-latest'
    enabled:bool=False
    concurrency:int=8
    timeout:int=60
    retries:int=2


def settings(path):
    values={}
    if Path(path).exists():
        for line in Path(path).read_text('utf-8-sig').splitlines():
            line=line.strip()
            if line and not line.startswith('#') and '=' in line:
                key,value=line.split('=',1);values[key.strip()]=value.strip().strip('\"\'')
    for key in ['TYPESAFE_API_KEY','TYPESAFE_MODEL','JEV_ENABLED','JEV_MAX_CONCURRENCY','JEV_TIMEOUT_SECONDS','JEV_MAX_RETRIES']:
        if key in os.environ:values[key]=os.environ[key]
    out=Settings(values.get('TYPESAFE_API_KEY',''),values.get('TYPESAFE_MODEL','jev-latest'),
        values.get('JEV_ENABLED','false').lower()=='true',int(values.get('JEV_MAX_CONCURRENCY',8)),
        int(values.get('JEV_TIMEOUT_SECONDS',60)),int(values.get('JEV_MAX_RETRIES',2)))
    if not re.fullmatch(r'jev-[A-Za-z0-9._-]+',out.model) or not 1<=out.concurrency<=8 or not 1<=out.timeout<=120 or not 0<=out.retries<=2:
        raise ValueError('Invalid bounded Jev configuration')
    return out


def validate_response(payload,questions):
    def finite(value):return type(value) in [int,float] and math.isfinite(value)
    if not isinstance(payload,dict) or not isinstance(payload.get('model'),str):raise ProviderError('JEV_INVALID_RESPONSE')
    answers=payload.get('answers');usage=payload.get('usage')
    if not isinstance(answers,dict) or set(answers)!=set(questions):raise ProviderError('JEV_ANSWER_COVERAGE')
    if not isinstance(usage,dict) or any(type(usage.get(k)) is not int or usage[k]<0 for k in ['input_tokens','output_tokens']):
        raise ProviderError('JEV_INVALID_USAGE')
    for key,q in questions.items():
        a=answers[key]
        if not isinstance(a,dict) or a.get('type')!=q['type']:raise ProviderError('JEV_ANSWER_TYPE')
        if q['type']=='noul':
            if not finite(a.get('noul')) or not 0<=a['noul']<=1:raise ProviderError('JEV_INVALID_NOUL')
            continue
        if not finite(a.get('confidence')) or not 0<=a['confidence']<=1:raise ProviderError('JEV_INVALID_CONFIDENCE')
        probs=a.get('probabilities')
        options=set(q['criteria']) if q['type']=='choice' else {str(i) for i in range(len(q['criteria']))}
        if not isinstance(probs,dict) or set(probs)!=options or any(not finite(v) or not 0<=v<=1 for v in probs.values()) or abs(sum(probs.values())-1)>0.025:
            raise ProviderError('JEV_INVALID_PROBABILITIES')
        if q['type']=='choice' and a.get('choice') not in options:raise ProviderError('JEV_INVALID_CHOICE')
        if q['type']=='score':
            if not finite(a.get('score')) or not 0<=a['score']<=len(options)-1:raise ProviderError('JEV_INVALID_SCORE')
            expected={str(i):v for i,v in enumerate(q['criteria'])}
            if a.get('legend')!=expected:raise ProviderError('JEV_INVALID_LEGEND')
    return payload


class JevBackend:
    external=True
    def __init__(self,cfg,transport=None):
        self.cfg=cfg;self.identity='typesafe:'+cfg.model
        self.transport=transport or urllib.request.urlopen

    def judge(self,state,questions,budget_authorized=False):
        if not self.cfg.enabled:raise ProviderError('JEV_DISABLED')
        if not self.cfg.key:raise ProviderError('JEV_KEY_MISSING')
        if not budget_authorized:raise ProviderError('JEV_TRIAL_BUDGET_UNAPPROVED')
        body=json.dumps({'model':self.cfg.model,'state':state,'questions':questions},ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
        if len(body)>32*1024*1024:raise ProviderError('JEV_REQUEST_TOO_LARGE')
        request=urllib.request.Request(ENDPOINT,data=body,headers={'Authorization':'Bearer '+self.cfg.key,'Content-Type':'application/json'})
        started=time.monotonic()
        # Retries are performed by the checkpointed caller, one recorded attempt
        # at a time. Never follow a redirect carrying the Authorization header.
        try:
            if self.transport is urllib.request.urlopen:
                class NoRedirect(urllib.request.HTTPRedirectHandler):
                    def redirect_request(self,*args,**kwargs):return None
                response=urllib.request.build_opener(NoRedirect).open(request,timeout=self.cfg.timeout)
            else:response=self.transport(request,timeout=self.cfg.timeout)
            with response:
                raw=response.read(4*1024*1024+1)
            if len(raw)>4*1024*1024:raise ProviderError('JEV_RESPONSE_TOO_LARGE')
            payload=strict_json(raw.decode('utf-8'))
        except urllib.error.HTTPError as error:
            category={401:'AUTH_REQUIRED',403:'JEV_FORBIDDEN',429:'RATE_LIMIT',529:'TRANSIENT',500:'TRANSIENT',502:'TRANSIENT',503:'TRANSIENT',504:'TRANSIENT'}.get(error.code,'JEV_HTTP_'+str(error.code))
            exception=ProviderError(category)
            retry=error.headers.get('Retry-After','') if error.headers else ''
            try:exception.retry_after=max(0,float(retry))
            except ValueError:
                try:exception.retry_after=max(0,(email.utils.parsedate_to_datetime(retry)-datetime.datetime.now(datetime.timezone.utc)).total_seconds())
                except (TypeError,ValueError):exception.retry_after=2
            raise exception from None
        except (urllib.error.URLError,TimeoutError):raise ProviderError('JEV_NETWORK_USAGE_UNKNOWN') from None
        except (ValueError,UnicodeError):raise ProviderError('JEV_INVALID_JSON') from None
        try:validate_response(payload,questions)
        except ProviderError as error:
            error.usage=payload.get('usage') if isinstance(payload,dict) else None
            raise
        return Result(payload,payload['usage'],payload['model'],round(time.monotonic()-started,6),
                      {'endpoint':ENDPOINT,'question_count':len(questions),'generated_rationale':False})
