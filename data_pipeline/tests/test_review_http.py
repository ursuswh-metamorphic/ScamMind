import unittest,tempfile,threading,sqlite3,json,re,urllib.request,urllib.error,shutil
from pathlib import Path
import yaml
from data_pipeline.config import ROOT
from data_pipeline.annotation.review_app import serve
from test_etsa import fixture
class LocalReviewHTTP(unittest.TestCase):
    def test_blind_review_csrf_evidence_and_adjudication_gates(self):
        parent=ROOT/'data_pipeline/private/tests';parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            tmp=Path(tmp)
            self.assertTrue(tmp.resolve().is_relative_to(parent.resolve()))
            for p in (ROOT/'data_pipeline/configs').glob('*.yaml'):shutil.copyfile(p,tmp/p.name)
            cfg=yaml.safe_load((tmp/'etsa.yaml').read_text());cfg['private_dir']=str(tmp);(tmp/'etsa.yaml').write_text(yaml.safe_dump(cfg))
            r=fixture();r['conversation'][0]['text']='Lịch họp. This is John Doe. Email test@example.org';sid=r['sample_id'];dbpath=tmp/'fixture.sqlite'
            with sqlite3.connect(dbpath) as db:db.execute('CREATE TABLE records(id TEXT PRIMARY KEY,payload TEXT)');db.execute('INSERT INTO records VALUES (?,?)',(sid,json.dumps(r)))
            db.close()
            (tmp/'active_run.json').write_text(json.dumps({'database':str(dbpath),'fingerprint':'fixture-fingerprint'}));(tmp/'pilot.json').write_text(json.dumps([{'sample_id':sid,'source':'ICFD','double_annotation':True}]))
            ready=threading.Event();state={}
            def callback(server):state['server']=server;ready.set()
            thread=threading.Thread(target=serve,args=(tmp/'etsa.yaml',0,callback),daemon=True);thread.start();self.assertTrue(ready.wait(10));server=state['server'];base='http://127.0.0.1:'+str(server.server_port)
            def get(path):
                with urllib.request.urlopen(base+path,timeout=5) as resp:return resp.read().decode()
            try:
                csrf=re.search("token='([a-f0-9]+)'",get('/')).group(1)
                context=json.loads(get('/context?id='+sid+'&reviewer=reviewer_a'));self.assertNotIn('original_label',context);self.assertNotIn('test@example.org',json.dumps(context));self.assertNotIn('John Doe',json.dumps(context))
                with self.assertRaises(urllib.error.HTTPError):get('/rationale?id='+sid+'&reviewer=reviewer_a')
                with self.assertRaises(urllib.error.HTTPError):get('/agentic?id='+sid+'&reviewer=reviewer_a')
                def post(kind,who='reviewer_a',**kwargs):
                    a={'sample_id':sid,'reviewer':who,'kind':kind,'label':'non_scam','redaction_checked':True,'observation_hash':context['observation_hash'],'evidence_turn_ids':[0],**kwargs}
                    req=urllib.request.Request(base+'/annotation',data=json.dumps(a).encode(),headers={'X-CSRF-Token':csrf,'Content-Type':'application/json'})
                    with urllib.request.urlopen(req,timeout=5) as resp:return json.loads(resp.read())
                self.assertTrue(post('blind_label')['saved']);self.assertIn('rationale',json.loads(get('/rationale?id='+sid+'&reviewer=reviewer_a')))
                self.assertIsNone(json.loads(get('/agentic?id='+sid+'&reviewer=reviewer_a'))['proposal'])
                # Private fixture proposal joins the existing UI only after blind labeling.
                from data_pipeline.annotation.agentic.checkpoint import Store
                folder=tmp/'agentic';store=Store(folder/'checkpoints.sqlite');store.initialize('fixture-run',{},[[r]]);bid,_=store.claim('fixture-run','fixture-worker',240)
                proposal={'sample_id':sid,'label_assessment':'non_scam','rationale_proposal':None,'needs_review':True,'evidence_turn_ids':[0],'decision':'REVIEW_REQUIRED'}
                store.finish('fixture-run',bid,'fixture-worker',[{'sample_id':sid,'state':'HUMAN_REVIEW','proposal':proposal,'review':{},'arbitration':None,'disagreements':[]}])
                (folder/'active.json').write_text(json.dumps({'run_id':'fixture-run','database':str(store.path),'phase':'calibration','source_fingerprint':'fixture-fingerprint','rubric_hash':'fixture-rubric'}))
                ai=json.loads(get('/agentic?id='+sid+'&reviewer=reviewer_a'));self.assertEqual(ai['proposal']['sample_id'],sid);self.assertFalse(ai['training_approved']);self.assertEqual(ai['verification_status'],'AI_REVIEWED_NOT_HUMAN_VERIFIED')
                with self.assertRaises(urllib.error.HTTPError):post('rationale_review',evidence_turn_ids=[99])
                with self.assertRaises(urllib.error.HTTPError):get('/provenance?id='+sid+'&reviewer=reviewer_a')
                criteria={k:'accept' for k in ['groundedness','temporal_validity','label_consistency','specificity','sufficiency','conciseness','defensive_relevance']}
                post('rationale_review',criteria=criteria)
                with self.assertRaises(urllib.error.HTTPError):post('adjudication','adjudicator',criteria=criteria)
                post('blind_label','reviewer_b');post('rationale_review','reviewer_b',criteria=criteria);self.assertFalse(post('adjudication','adjudicator',criteria=criteria)['training_approval_changed'])
                view=json.loads(get('/provenance?id='+sid+'&reviewer=adjudicator'));self.assertEqual(len(view['independent_reviews']),2);self.assertEqual(set(view['criteria']),set(criteria));self.assertEqual(view['rationale'],r['rationale'])
            finally:server.shutdown();server.server_close();thread.join(5)
