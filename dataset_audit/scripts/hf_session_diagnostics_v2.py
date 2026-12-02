"""Credential-safe login diagnostics: presence flags and SDK status only."""
from common import ROOT,dump
import os
from huggingface_hub import HfApi,constants
def status(api):
    out={}
    try:api.whoami();out['whoami']='OK'
    except Exception as e:
        response=getattr(e,'response',None);out['whoami']='FAILED';out['error_type']=type(e).__name__;out['http_status']=response.status_code if response is not None else None
    return out
def main():
    flags={k:k in os.environ for k in ['HF_TOKEN','HUGGING_FACE_HUB_TOKEN','HF_HOME','HF_TOKEN_PATH','HF_ENDPOINT']}
    out={'environment_presence_only':flags,'sdk_default_endpoint':constants.ENDPOINT=='https://huggingface.co','sdk_token_file_exists':__import__('pathlib').Path(constants.HF_TOKEN_PATH).is_file(),'default_sdk':status(HfApi())}
    # Process-local removal of credential overrides; values are never read or printed.
    for name in ['HF_TOKEN','HUGGING_FACE_HUB_TOKEN']:
        if name in os.environ:del os.environ[name]
    out['cached_session_without_env_override']=status(HfApi())
    try:
        info=HfApi(token=False).dataset_info('rishia2220/icfd-31k')
        out['public_metadata']={'status':'OK','revision':info.sha,'gated':info.gated}
    except Exception as e:out['public_metadata']={'status':'FAILED','error_type':type(e).__name__}
    dump('results/hf_session_diagnostics_v2.json',out);print(out)
if __name__=='__main__':main()
