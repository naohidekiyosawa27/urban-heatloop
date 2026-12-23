import sys, json, pathlib, numpy as np, pandas as pd
P=pathlib.Path(__file__).resolve().parents[1];R=P/'research';sys.path.insert(0,str(R))
import model as M, optimize as O
base={**M.BASE,**O.EXTRA}
def read(n):return json.loads(pd.read_csv(R/(n+'.csv')).to_json(orient='records'))
def conv(x):return x.tolist() if hasattr(x,'tolist') else x
def calc(p,kw):
 z=O.solve(p,kw);O.check(z);q=O.row(z,p['disc']);return {**q,'qi_h':z['qi_h'].tolist(),'bg_h':z['bg_h'].tolist(),'lpgh':z['lpgh'].tolist(),'pv_h':z['pv_h'].tolist(),'ghg':{k:float(v) for k,v in z['ghg'].items()}}
data={'base':base,'constants':{'LPG_MEAL':float(M.LPG_MEAL),'DAY':M.DAY,'H':M.H,'LHV':M.LHV,'LHV_CH4':M.LHV_CH4,'RHO_CH4':M.RHO_CH4,'GWP':M.GWP},'load':M.load.tolist(),'solar':M.solar.tolist(),'stress':read('opt_stress'),'mc':read('opt_mc'),'sensitivity':read('opt_sensitivity'),'sweep':read('opt_sweep'),'thresholds':read('opt_thresholds')[0],'fourE':read('four_e'),'stakeholders':read('stakeholders'),'parameters':read('parameter_register'),'extraParameters':read('opt_parameters'),'menu':read('menu'),'baseline':calc(base,24)}
# JSON normalization; test a grid of input values including all stress cases
tests=[]
rng=np.random.default_rng(32)
cases=[({},24),({'avoid_cost':0},24),({'lpg_price':6333},24),({'contract_usd_gj':17.2},24),({'contract_usd_gj':30},24),({'availability':.8},24),({'util':.75},24)]
for _ in range(30):cases.append(({'contract_usd_gj':float(rng.uniform(15,30)),'availability':float(rng.uniform(.7,1)),'util':float(rng.uniform(.65,1)),'avoid_cost':float(rng.uniform(0,1)),'ghi':float(rng.uniform(4.5,5.77)),'leak':float(rng.uniform(.01,.08)),'lpg_price':float(rng.uniform(6333,18333)),'disc':float(rng.uniform(.05,.12))},int(rng.integers(10,41))))
for p,kw in cases:tests.append({'inputs':p,'kw':kw,'expected':calc({**base,**p},kw)})
def dump(path,obj):
 def fix(x):
  if isinstance(x,dict):return {k:fix(v) for k,v in x.items()}
  if isinstance(x,list):return [fix(v) for v in x]
  if isinstance(x,(float,np.floating)) and not np.isfinite(x):return None
  return x
 path.write_text(json.dumps(fix(obj),allow_nan=False,separators=(',',':')))
dump(P/'dist/assets/data.json',data);dump(P/'tools/python_truth.json',tests)
print('Python cases',len(tests))
