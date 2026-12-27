"""S4 extension to original published S0-S3 model.py. Counterfactual economic cost, not guaranteed AD tariff."""
from pathlib import Path
import json, numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy.stats import spearmanr
from scipy.optimize import brentq
import model as m
P=Path(__file__).resolve().parent
SEED=20261227; N=10000
S4=dict(pv_kw=24,ad_cap_mult=.8,labour=45e6,util=.95,waste_fee=420000,pv_unit=13e6,contingency=.05)
# Conditional eligibility assumptions, not empirical distributions. 150k paper assumption and 450k BPK comparison.
Q={'ad_cap_mult':(.65,.8,1),'labour':(40e6,45e6,60e6),'util':(.9,.95,1),'waste_fee':(150000,420000,450000),'lpg_price':(16000,16000,18333),'contingency':(0,.05,.10)}
# Broad case leaves original distribution untouched except for potential retrofit allocation, explicit contingency.
B={'ad_cap_mult':(.65,.8,1.6),'labour':(40e6,45e6,90e6),'waste_fee':(0,150000,450000),'contingency':(0,.05,.10)}
def solve(p):
 z=m.solve(p,3); ref=m.solve(p,0); d=np.asarray(p['disc'])
 cont=z['cap']*p.get('contingency',0); z['cap']=z['cap']+cont; z['npv']=z['npv']-cont; z['npc']=z['npc']+cont
 ann=(1-(1+d)**-m.H)/d;z['lcoh']=z['npc']/(z['q']*m.DAY*ann);z['cost_meal']=z['npc']/(z['meals']*m.DAY*ann)
 # Allocate upfront contingency to PV for a consistent delivered/gross LCOE.
 pc=z['pv_cap']*p.get('contingency',0); used=z['pv']-z['curtail']; z['lcoe']=np.divide(pc,used*m.DAY*ann,out=np.zeros_like(used,dtype=float),where=used>1e-9)+z['lcoe']; z['lcoe_gross']=np.divide(pc,z['pv']*m.DAY*ann,out=np.zeros_like(used,dtype=float),where=z['pv']>1e-9)+z['lcoe_gross']
 z['rghg']=1-z['co2']/ref['co2'];z['nocredit']=1-z['co2']/(ref['co2']-ref['ghg']['Landfill methane']*m.DAY)
 z['r8_nom']=z['replace8']*(1+d)**8;z['r10_nom']=z['replace10']*(1+d)**10
 z['pay']=z['cap']/np.maximum(z['annual_sav'],1e-9)
 z['refco2']=ref['co2'];z['contingency_cost']=cont
 return z
def npvat(z,r):
 A=(1-(1+r)**-m.H)/r if r!=0 else m.H
 return -z['cap']+z['annual_sav']*A-z['r8_nom']/(1+r)**8-z['r10_nom']/(1+r)**10
def result(p,z):
 r=brentq(lambda r:npvat(z,r),-.5,1) if npvat(z,-.5)*npvat(z,1)<0 else float('nan')
 cf=np.r_[-float(z['cap']),np.repeat(float(z['annual_sav']),15)];cf[8]-=float(z['r8_nom']);cf[10]-=float(z['r10_nom'])
 c=np.cumsum(cf/(1+p['disc'])**np.arange(16));inds=np.flatnonzero(c>=0);pb=float(inds[0]-1-c[inds[0]-1]/(c[inds[0]]-c[inds[0]-1])) if len(inds) and inds[0]>0 else None
 return {**{k:float(z[k]) for k in ['cap','npv','annual_sav','op','refop','rlpg','rghg','nocredit','lcoe','lcoh','cost_meal','q','qi','bgq','lpg','ref_lpg','gas','pv','grid','flare','waste','digest','co2','refco2','contingency_cost','adcap','pv_cap','replace8','replace10']},'irr':r,'discounted_payback':pb,'npv12':float(npvat(z,.12)),'fee_break_even':float(p['waste_fee']-z['npv']/((1-1.08**-15)/.08)/(z['waste']*.365)),'fee_irr12':float(p['waste_fee']-npvat(z,.12)/((1-1.12**-15)/.12)/(z['waste']*.365))}
base={**m.BASE,**S4}
cases={'S4 fee unconfirmed (150k)':{**base,'waste_fee':150000},'S4 qualified benchmark (420k)':base,'S4 lower utilisation (90%)':{**base,'util':.90},'S4 450k comparator':{**base,'waste_fee':450000},'S4 no AD discount':{**base,'ad_cap_mult':1},'S4 no CAPEX contingency':{**base,'contingency':0},'S4 stretch (95% utilisation)':{**base,'ad_cap_mult':.65,'waste_fee':450000},'S4 stretch (100% utilisation)':{**base,'util':1,'ad_cap_mult':.65,'waste_fee':450000}}
det=pd.DataFrame([dict(case=k,**result(p,solve(p))) for k,p in cases.items()]);det.to_csv(P/'s4_deterministic.csv',index=False)
print(det[['case','cap','npv','irr','rlpg','rghg','fee_break_even','fee_irr12']].to_string(index=False))
def sample(kind,n,seed):
 rng=np.random.default_rng(seed);p={**m.BASE,'pv_kw':24}
 ranges={**m.RANGES,**(Q if kind=='Qualified' else B)}
 for k,(lo,mo,hi) in ranges.items():p[k]=rng.triangular(lo,mo,hi,n)
 return p,ranges
rows=[];rank=[];data={}
for kind in ['Broad','Qualified']:
 p,ranges=sample(kind,N,SEED)
 for year in [2030,2035,2045]:
  for path in m.PATHS:
   a=m.applypath(p,year,path);z=solve(a);joint=(z['rlpg']>=.8)&(z['rghg']>=.5); pos=z['npv']>0; t12=npvat(z,.12)>0
   q=np.quantile(z['npv'],[.05,.5,.95]);rows.append(dict(kind=kind,year=year,path=path,n=N,P_NPV=float(pos.mean()),P_joint=float(joint.mean()),P_all=float((pos&joint).mean()),P_NPV_at12=float(t12.mean()),npv5=q[0],npv50=q[1],npv95=q[2],rlpg50=float(np.median(z['rlpg'])),rghg50=float(np.median(z['rghg'])),rlpg5=float(np.quantile(z['rlpg'],.05)),rlpg95=float(np.quantile(z['rlpg'],.95)),rghg5=float(np.quantile(z['rghg'],.05)),rghg95=float(np.quantile(z['rghg'],.95))))
   if year==2030 and path=='Reference':
    data[kind]=z['npv']/1e6
    for key in ranges:
     if np.std(a[key])>0:rank.append(dict(kind=kind,parameter=key,npv=float(spearmanr(a[key],z['npv']).statistic),lcoe=float(spearmanr(a[key],z['lcoe']).statistic),rlpg=float(spearmanr(a[key],z['rlpg']).statistic),rghg=float(spearmanr(a[key],z['rghg']).statistic)))
    pd.DataFrame({'npv':z['npv'],'rlpg':z['rlpg'],'rghg':z['rghg'],'npv_at12':npvat(z,.12)}).to_csv(P/f's4_draws_{kind.lower()}.csv',index=False)
mc=pd.DataFrame(rows);mc.to_csv(P/'s4_mc.csv',index=False);sr=pd.DataFrame(rank);sr.to_csv(P/'s4_sensitivity.csv',index=False)
print(mc[(mc.path=='Reference')].to_string(index=False))
local=[]
for k,(lo,mode,hi) in Q.items():
 if k=='lpg_price' or k in base:
  local.append(dict(parameter=k,low=lo,high=hi,npv_low=float(solve({**base,k:lo})['npv']),npv_high=float(solve({**base,k:hi})['npv'])))
for k in ['pv_unit','digest_fee','disc','yield_bg','meal_factor']:
 lo,_,hi=m.RANGES[k];local.append(dict(parameter=k,low=lo,high=hi,npv_low=float(solve({**base,k:lo})['npv']),npv_high=float(solve({**base,k:hi})['npv'])))
pd.DataFrame(local).to_csv(P/'s4_local.csv',index=False)
# capacity sweep using same qualified assumptions (sizing remains fixed after search)
sweep=[]
for kw in range(0,61,2):
 z=solve({**base,'pv_kw':kw});sweep.append(dict(pv_kw=kw,npv=float(z['npv']),rlpg=float(z['rlpg']),rghg=float(z['rghg'])))
pd.DataFrame(sweep).to_csv(P/'s4_sizing.csv',index=False)
# no hidden selection: report if 26 is not best for qualified case
print('max qualified 80% LPG',max([x for x in sweep if x['rlpg']>=.8],key=lambda x:x['npv']))
# convergence
conv=[]
for kind,arr in data.items():
 for k in [1000,2500,5000,10000]:conv.append({'kind':kind,'n':k,'P_NPV':float((arr[:k]>0).mean()),'npv50':float(np.median(arr[:k])*1e6)})
pd.DataFrame(conv).to_csv(P/'s4_convergence.csv',index=False)
plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(7,3.6))
for k,x in data.items():ax.hist(x,bins=65,alpha=.58,label=k,color={'Broad':'#8C9EAB','Qualified':'#286D9C'}[k],density=True)
ax.axvline(0,color='#B14D31',lw=2);ax.set(xlabel='Incremental NPV (million IDR)',ylabel='Density',title='2030 reference • 10,000 draws per eligibility set');ax.legend();fig.tight_layout();fig.savefig(P/'s4_mc.png',dpi=220);plt.close(fig)
fig,ax=plt.subplots(figsize=(7,3.8));a=sr[sr.kind=='Qualified'].assign(abs=lambda d:d.npv.abs()).nlargest(9,'abs').sort_values('npv');ax.barh(a.parameter,a.npv,color=np.where(a.npv>=0,'#286D9C','#B14D31'));ax.axvline(0,color='k',lw=.6);ax.set(xlabel='Spearman rank correlation with NPV',title='Qualified 2030 reference • global sensitivity');fig.tight_layout();fig.savefig(P/'s4_sensitivity.png',dpi=220);plt.close(fig)
fees=np.linspace(0,500000,101);utils=np.linspace(.65,1,71);xx,yy=np.meshgrid(fees,utils);z=solve({**base,'waste_fee':xx,'util':yy})
fig,ax=plt.subplots(figsize=(7,3.8));im=ax.contourf(xx/1000,yy*100,z['npv']/1e6,levels=20,cmap='RdYlGn');ax.contour(xx/1000,yy*100,z['npv']/1e6,levels=[0],colors='black');ax.contour(xx/1000,yy*100,npvat(z,.12)/1e6,levels=[0],colors='#295D99',linestyles='--');ax.scatter([420],[95],c='white',edgecolor='black',marker='*',s=120);ax.set(xlabel='Avoided baseline treatment cost (thousand IDR/t)',ylabel='Utilisation (%)',title='S4 threshold: NPV = 0 (black); return hurdle 12% (blue)');fig.colorbar(im,ax=ax,label='NPV (million IDR)');fig.tight_layout();fig.savefig(P/'s4_threshold.png',dpi=220);plt.close(fig)
json.dump({'base':S4,'deterministic':json.loads(det.to_json(orient='records')),'mc':json.loads(mc.to_json(orient='records')),'sensitivity':json.loads(sr.to_json(orient='records')),'local':local,'conditional_ranges':Q,'broad_ranges':B,'sizing':sweep,'seed':SEED,'n':N},open(P/'s4.json','w'),indent=2)
