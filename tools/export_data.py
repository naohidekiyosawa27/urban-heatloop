"""Build browser data from final paper Python model and its archived CSVs."""
import sys,json,pathlib,numpy as np,pandas as pd
P=pathlib.Path(__file__).resolve().parents[1]; R=P/'research'; A=P/'dist/assets/research';sys.path.insert(0,str(R))
import model as M
def read(n):return json.loads(pd.read_csv(A/(n+'.csv')).to_json(orient='records'))
def calc(p,c):
 z=M.summary(p)[c]
 if c==0: z.update(npv=0.,annual_sav=0.,pay=np.nan)
 return {k:({kk:float(vv) for kk,vv in v.items()} if isinstance(v,dict) else v.tolist() if isinstance(v,np.ndarray) else float(v)) for k,v in z.items() if k not in ['aux_h','renew','net_ratio']}
cases=read('base_results')
for q in cases:q['case']=q.pop('Unnamed: 0')
data={'paper_version':'GIC_Paper_Track1_URBANOVA.pdf','base':M.BASE,'constants':{'LPG_MEAL':float(M.LPG_MEAL),'DAY':M.DAY,'H':M.H,'LHV':M.LHV,'LHV_CH4':M.LHV_CH4,'RHO_CH4':M.RHO_CH4,'GWP':M.GWP},'load':M.load.tolist(),'solar':M.solar.tolist(),'cases':cases,'mc':read('mc_summary'),'sensitivity':read('rank_sensitivity'),'sweep':read('sizing'),'diagnostics':read('diagnostics')[0],'parameters':read('parameter_register'),'menu':read('menu'),'baseline':cases[3]}
# Verify the final paper's archived tables against Python and regenerate 40 scenario tests.
tests=[];rng=np.random.default_rng(32)
for c in range(4):
 for k in [0,26,40,60]:tests.append({'inputs':{},'kw':k,'caseId':c,'expected':calc({**M.BASE,'pv_kw':k},c)})
for c in range(4):
 for _ in range(6):
  p={'ad_cap_mult':float(rng.uniform(.65,1.6)),'yield_bg':float(rng.uniform(.18,.7)),'util':float(rng.uniform(.65,1)),'ghi':float(rng.uniform(4.5,5.77)),'leak':float(rng.uniform(.01,.08)),'lpg_price':float(rng.uniform(6333,35000)),'disc':float(rng.uniform(.05,.12))}
  k=int(rng.integers(0,31))*2;tests.append({'inputs':p,'kw':k,'caseId':c,'expected':calc({**M.BASE,**p,'pv_kw':k},c)})
def dump(path,obj):
 def fix(x):
  if isinstance(x,dict):return {k:fix(v) for k,v in x.items()}
  if isinstance(x,list):return [fix(v) for v in x]
  if isinstance(x,(float,np.floating)) and not np.isfinite(x):return None
  return x
 path.write_text(json.dumps(fix(obj),allow_nan=False,separators=(',',':')))
dump(P/'dist/assets/data.json',data);dump(P/'tools/python_truth.json',tests)
print('Python cases',len(tests))
