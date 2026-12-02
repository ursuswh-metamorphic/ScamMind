"""Loopback-only review server. Text/annotations remain private. No model API."""
import json,sqlite3,secrets,argparse
from contextlib import contextmanager,closing
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from data_pipeline.config import ROOT,load,digest
from data_pipeline.annotation.review_queue import redact,agreement
from data_pipeline.quality.validators import review_allowed
from data_pipeline.storage import unpack
from data_pipeline.annotation.agentic import review_bridge
from data_pipeline.annotation.agentic.privacy import redact_text

def display_redact(text):
    return redact(redact_text(text)[0])
def serve(config_path=None,port=8765,ready=None):
    cfg=load(config_path);private=ROOT/cfg['private_dir'];active=json.loads((private/'active_run.json').read_text());pilots=json.loads((private/'pilot.json').read_text());ids={r['sample_id'] for r in pilots};csrf=secrets.token_hex(24)
    def current_queue():
        merged={r['sample_id']:r for r in pilots}
        for r in review_bridge.queue(private,active.get('fingerprint',''),cfg):
            if r['sample_id'] in merged:r['double_annotation']=r['double_annotation'] or merged[r['sample_id']]['double_annotation']
            merged[r['sample_id']]=r
        return list(merged.values())
    @contextmanager
    def conn():
        db=sqlite3.connect(private/'annotations.sqlite')
        try:
            db.execute('CREATE TABLE IF NOT EXISTS reviews(sample TEXT, reviewer TEXT, kind TEXT, payload TEXT, PRIMARY KEY(sample,reviewer,kind))')
            yield db
            db.commit()
        finally:db.close()
    def get_record(sid):
        with closing(sqlite3.connect(active['database'])) as db:row=db.execute('SELECT payload FROM records WHERE id=?',(sid,)).fetchone()
        if not row or sid not in {r['sample_id'] for r in current_queue()}:raise PermissionError('Sample not in permitted pilot/audit')
        r=unpack(row[0])
        if not review_allowed(r,cfg):raise PermissionError('Source review permission blocked')
        return r
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,data,code=200,html=False):
            body=data.encode() if html else json.dumps(data,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def do_GET(self):
            try:
                if self.headers.get('Host') not in ['127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port)]:raise PermissionError('Invalid local host')
                u=urlparse(self.path);q=parse_qs(u.query)
                if u.path=='/':return self.reply((Path(__file__).with_name('review.html')).read_text('utf-8').replace('__CSRF__',csrf),html=True)
                if u.path=='/queue':return self.reply(current_queue())
                sid=q.get('id',[''])[0];reviewer=q.get('reviewer',[''])[0];r=get_record(sid)
                if reviewer not in cfg['quality_gates']['reviewer_ids']+cfg['quality_gates']['adjudicator_ids']:raise PermissionError('Unknown reviewer')
                if u.path=='/context':return self.reply({'sample_id':sid,'conversation':[dict(t,text=display_redact(t['text'])) for t in r['conversation']],'observation_hash':digest(json.dumps(r['conversation'],sort_keys=True)),'warning':'Best-effort redaction. Check names/address/identifiers; use insufficient evidence if unsafe.'})
                if u.path=='/rationale':
                    with conn() as db:prior=db.execute('SELECT 1 FROM reviews WHERE sample=? AND reviewer=? AND kind=?',(sid,reviewer,'blind_label')).fetchone()
                    if not prior:raise PermissionError('Blind label must be saved first')
                    return self.reply({'rationale':display_redact(r['rationale'] or ''),'criteria':cfg['quality_gates']['review_criteria']})
                if u.path=='/agentic':
                    if reviewer not in cfg['quality_gates']['adjudicator_ids']:
                        with conn() as db:prior=db.execute('SELECT 1 FROM reviews WHERE sample=? AND reviewer=? AND kind=?',(sid,reviewer,'blind_label')).fetchone()
                        if not prior:raise PermissionError('Blind label must be saved before AI proposal view')
                    return self.reply(review_bridge.proposal(private,active.get('fingerprint',''),sid))
                if u.path=='/provenance':
                    if reviewer not in cfg['quality_gates']['adjudicator_ids']:raise PermissionError('Adjudication only')
                    with conn() as db:reviews=[json.loads(p[0]) for p in db.execute('SELECT payload FROM reviews WHERE sample=? AND kind=?',(sid,'rationale_review'))]
                    return self.reply({'source':{k:r[k] for k in ['source_reference','original_label','annotation_origin','license_status','quality_flags']},'rationale':display_redact(r['rationale'] or ''),'independent_reviews':reviews,'criteria':cfg['quality_gates']['review_criteria']})
                self.reply({'error':'not found'},404)
            except (ValueError,PermissionError) as e:self.reply({'error':str(e)},403)
        def do_POST(self):
            try:
                if self.headers.get('Host') not in ['127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port)]:raise PermissionError('Invalid local host')
                if self.headers.get('X-CSRF-Token')!=csrf:raise PermissionError('Local CSRF check failed')
                n=int(self.headers.get('Content-Length',0))
                if not 0<n<=1048576:raise ValueError('Invalid payload size')
                a=json.loads(self.rfile.read(n));r=get_record(a['sample_id']);who=a['reviewer'];kind=a['kind']
                allowed=cfg['quality_gates']['adjudicator_ids'] if kind=='adjudication' else cfg['quality_gates']['reviewer_ids']
                if who not in allowed:raise PermissionError('Role not permitted')
                if kind not in ['blind_label','rationale_review','adjudication']:raise ValueError('Unknown annotation stage')
                if a.get('label') not in ['scam','non_scam','insufficient_evidence']:raise ValueError('Invalid reviewed label')
                if not a.get('redaction_checked'):raise ValueError('Redaction review required')
                if any(i not in {t['turn_id'] for t in r['conversation']} for i in a.get('evidence_turn_ids',[])):raise ValueError('Evidence beyond observation')
                if a.get('observation_hash')!=digest(json.dumps(r['conversation'],sort_keys=True)):raise ValueError('Stale observation')
                if a.get('new_rationale') and r['license_status']=='PEER_REVIEW_ONLY':raise PermissionError('Annotation permission blocked')
                if any(c not in cfg['quality_gates']['review_criteria'] or v not in ['accept','reject','uncertain'] for c,v in a.get('criteria',{}).items()):raise ValueError('Invalid criterion judgement')
                if kind!='blind_label' and set(a.get('criteria',{}))!=set(cfg['quality_gates']['review_criteria']):raise ValueError('All rationale criteria required')
                if any(v=='reject' for v in a.get('criteria',{}).values()) and not a.get('rejection_reason','').strip():raise ValueError('Rejection reason required')
                with conn() as db:
                    if kind=='rationale_review' and not db.execute('SELECT 1 FROM reviews WHERE sample=? AND reviewer=? AND kind=?',(a['sample_id'],who,'blind_label')).fetchone():raise PermissionError('Blind label first')
                    if kind=='adjudication':
                        required=2 if next(p['double_annotation'] for p in current_queue() if p['sample_id']==a['sample_id']) else 1
                        n=db.execute('SELECT COUNT(DISTINCT reviewer) FROM reviews WHERE sample=? AND kind=?',(a['sample_id'],'rationale_review')).fetchone()[0]
                        if n<required:raise PermissionError('Independent reviews missing')
                    db.execute('INSERT OR REPLACE INTO reviews VALUES (?,?,?,?)',(a['sample_id'],who,kind,json.dumps(a,ensure_ascii=False)))
                self.reply({'saved':True,'training_approval_changed':False})
            except (ValueError,KeyError,PermissionError) as e:self.reply({'error':str(e)},400)
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    if ready:ready(server)
    print('Local ETSA review: http://127.0.0.1:'+str(server.server_port),flush=True);server.serve_forever()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config');p.add_argument('--port',type=int,default=8765);a=p.parse_args();serve(a.config,a.port)
