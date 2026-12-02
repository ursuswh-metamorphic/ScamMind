"""Reuse SDK-managed local HF authentication. Never read/print/serialize tokens."""
from common import ROOT, dump
import subprocess,shutil,sys,datetime
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download,constants

def main():
    repo='rishia2220/icfd-31k'
    report={'dataset':repo,'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'credential_handling':'SDK-managed cached session only; no credential values recorded','terms_acceptance':'USER_ONLY','full_audit_status':'UNVERIFIED'}
    active_path=Path(constants.HF_TOKEN_PATH)
    report['sdk_token_file_exists']=active_path.is_file()
    if active_path.is_file():
        report['sdk_token_file_modified_utc']=datetime.datetime.fromtimestamp(active_path.stat().st_mtime,datetime.timezone.utc).isoformat()
    cli=shutil.which('hf')
    legacy=Path(sys.executable).parent/'Scripts'/'huggingface-cli.exe'
    command=[cli,'auth','whoami'] if cli else [str(legacy),'whoami'] if legacy.exists() else None
    report['whoami_command']='hf auth whoami' if cli else 'huggingface-cli whoami (installed legacy equivalent)' if command else 'SDK whoami; CLI unavailable'
    if command:
        try:
            proc=subprocess.run(command,capture_output=True,text=True,timeout=45)
            report['whoami_cli_exit_code']=proc.returncode
        except OSError as e:
            report['whoami_cli_status']='BLOCKED_BY_OS_POLICY';report['whoami_cli_winerror']=getattr(e,'winerror',None)
        except subprocess.TimeoutExpired:
            report['whoami_cli_status']='TIMEOUT'
        # CLI output can contain account details; do not export it to the report.
    api=HfApi()
    try:
        api.whoami()
        report['authentication']='LOGGED_IN'
    except Exception as e:
        report['authentication']='NOT_LOGGED_IN_OR_INVALID_SESSION'
        report['authentication_error_type']=type(e).__name__
    try:
        # Public metadata is inspected anonymously; gated content still uses the saved session below.
        info=HfApi(token=False).dataset_info(repo,files_metadata=True)
        report['revision']=info.sha;report['gated']=info.gated
        files=[{'path':s.rfilename,'size':s.size} for s in info.siblings]
        dump('raw/DS02_full/_file_listing_v2.json',{'revision':info.sha,'files':files})
        path=hf_hub_download(repo_id=repo,repo_type='dataset',filename='release_summary.json',revision=info.sha,local_dir=ROOT/'raw'/'DS02_full',cache_dir=ROOT/'.hf_cache')
        report['release_summary_access']='GRANTED';report['release_summary_local_path']=str(Path(path).relative_to(ROOT))
        report['full_audit_status']='ACCESS_GRANTED_AUDIT_PENDING'
    except Exception as e:
        report['release_summary_access']='DENIED_OR_UNAVAILABLE';report['access_error_type']=type(e).__name__
        response=getattr(e,'response',None)
        if response is not None:report['http_status']=response.status_code
    dump('results/icfd_access_v2.json',report)
    print({k:report.get(k) for k in ['whoami_command','authentication','release_summary_access','access_error_type','http_status','revision']})
if __name__=='__main__':main()
