import sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from data_pipeline.pipeline import run
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config')
    try:run(p.parse_args().config)
    except Exception as e:
        print('Pipeline error type:',type(e).__name__,'sqlite_code:',getattr(e,'sqlite_errorname',None),flush=True);raise
