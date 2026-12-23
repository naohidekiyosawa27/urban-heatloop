"""Co-located shared digestion (paid capacity) screening; no new technology performance assumptions.
Run from the included directory structure with study/model.py and optim/optimize.py.
"""
from pathlib import Path
import sys
import numpy as np,pandas as pd,matplotlib.pyplot as plt
from scipy.stats import spearmanr
from scipy.optimize import brentq
HERE=Path(__file__).resolve().parent
if not (HERE/'model.py').exists():sys.path.insert(0,str(HERE.parent/'study'))
import model as M
P=HERE
# costs are incremental buyer-side real IDR. No grants, no carbon credits, no new revenue.
# IEA Outlook 2025 Fig 2.5: biomethane average approximate 15/17/22 USD/GJ (large/medium/small).
# Use 22 USD/GJ gross RAW energy as deliberately conservative bundled digestion contract proxy (NOT measured offer).
# 15–30 stress envelope derived from the report's scale/cost range; apply even to unused gas.
AD_PRICE=22; FX=16000; CART_CAP=10e6; CART_EN=2.; HANDLING=100000.; NETWORK=50e6; INDUCTION=30e6
EXTRA=dict(contract_usd_gj=AD_PRICE,cart_cap=CART_CAP,cart_en=CART_EN,handling=HANDLING,network=NETWORK,induction=INDUCTION,availability=1.,avoid_cost=1.)
EXTRA_RANGES=dict(contract_usd_gj=(15,22,30),cart_cap=(7e6,10e6,20e6),cart_en=(1,2,4),handling=(50000,100000,250000),network=(35e6,50e6,85e6),induction=(20e6,30e6,50e6),availability=(.7,.95,1),avoid_cost=(0,.7,1))
def solve(p,kw,mode='shared'):
 a=lambda k:np.asarray(p[k]); ref=M.solve(p,0); w=a('waste')*a('util'); meals=a('meals')*a('util'); q=ref['q']; vs=w*a('ts')*a('vs')
 # Same waste throughput and AD process coefficients as original; distributed kitchen co-located at AD host.
 # availability is available fraction of DAILY gas after process use; unavailable surplus flared, not recovered.
 gas=vs*a('yield_bg'); methane=gas*a('ch4'); gross=methane*M.LHV_CH4; lost=gross*a('leak'); heat=w/1000*a('ad_heat')/3.6
 own=np.minimum(gross-lost,heat/a('eta_boiler')); heatgap=np.maximum(heat-own*a('eta_boiler'),0)
 gas_avail=np.maximum(gross-lost-own,0)*a('availability'); pv=kw*a('ghi')*a('pr')+0*w
 # contracted AD energy is grid-served; PV on kitchen + cart bus. On-site e-cart replaces 20 km round trip.
 adgrid=w/1000*a('ad_el')+heatgap
 cart=a('cart_en')+0*w; ah=cart[...,None]/24; qh=q[...,None]*M.load; pvh=pv[...,None]*M.solar
 pv_cart=np.minimum(pvh,ah); gridcart=(ah-pv_cart).sum(-1); pvi=np.minimum(np.maximum(pvh-pv_cart,0),qh/a('eta_ind')[...,None]); qi=pvi*a('eta_ind')[...,None]; residual=qh-qi; r=residual.sum(-1)
 bgq=np.minimum(r,gas_avail*a('eta_bio')); bg_use=bgq/a('eta_bio'); frac=np.divide(bgq,r,out=np.zeros_like(r),where=r>0); bgh=residual*frac[...,None]; lpgh=residual-bgh; lpg=lpgh.sum(-1)/a('eta_lpg')/M.LHV
 flare=gross-lost-own-bg_use; curtail=(pvh-pv_cart-pvi).sum(-1); grid=adgrid+gridcart; aux=adgrid+cart
 water=np.maximum(0,w*a('ts')/.13-w); digest=w+water-gas*(a('ch4')*M.RHO_CH4+(1-a('ch4'))*1.977)
 draw=bgh/a('eta_bio')[...,None]; accum=np.cumsum(bg_use[...,None]/24-draw,axis=-1); buffer=(accum.max(-1)-accum.min(-1))/(M.LHV_CH4*a('ch4'))
 # Full physical upstream AD inventory retained even though host assets not purchased by operator. 
 ghg={'LPG':lpg*M.LHV*a('lpg_ef'),'Grid':grid*a('grid_ef'),'PV lifecycle':pv*a('pv_ef'),'Methane leakage':methane*a('leak')*M.RHO_CH4*M.GWP,'Landfill methane':0*w,'Diesel collection':0*w,'Landfill operation':0*w,'Digestate handling':w*a('digest_ef'),'AD infrastructure':w*a('ad_asset_ef'),'EV / cooker infrastructure':w*a('other_asset_ef')}
 co2=sum(ghg.values())*M.DAY
 # cost contract includes upstream AD operation, capital recovery, energy, digestate and cost of feedstock, without assuming zero-cost AD.
 # Additional local sorting/transport (handling) and electric cart, network, induction equipment charged.
 adcap=52237*FX*(30/200)**.6*a('ad_cap_mult') if mode=='owned' else 0*w
 pvcap=kw*a('pv_unit'); cartcap=a('cart_cap'); net=a('network'); ind=a('induction') if kw>0 else 0.; cap=pvcap+cartcap+net+ind+adcap
 fee=gross*.0036*FX*a('contract_usd_gj')*M.DAY if mode=='shared' else 0*w
 adopex=0*w if mode=='shared' else (a('labour')+.04*adcap+M.DAY*(adgrid*a('grid_price')+w/1000*a('digest_fee')))
 opex=M.DAY*(lpg*a('lpg_price')+gridcart*a('grid_price')+w/1000*a('handling'))+fee+adopex+.015*pvcap+.04*(cartcap+net+ind)
 # Full-service reference includes avoided original disposal and diesel; avoid_cost tests share of cash actually avoidable.
 refop=M.DAY*(ref['lpg']*a('lpg_price')+a('avoid_cost')*(a('km')*a('diesel_l_km')*a('diesel_price')+w/1000*a('waste_fee')))
 annual=refop-opex; disc=a('disc'); ann=(1-(1+disc)**-M.H)/disc
 repl8=.35*cartcap+.30*ind; repl10=.10*pvcap+.10*net+.15*adcap
 npc=cap+opex*ann+repl8/(1+disc)**8+repl10/(1+disc)**10; npv=refop*ann-npc
 lcoe=np.divide(pvcap+.015*pvcap*ann+.10*pvcap/(1+disc)**10,pv*M.DAY*ann,out=np.full_like(pv,np.nan,dtype=float),where=pv>0)
 lcoe_used=np.divide(pvcap+.015*pvcap*ann+.10*pvcap/(1+disc)**10,(pv-curtail)*M.DAY*ann,out=np.full_like(pv,np.nan,dtype=float),where=pv-curtail>1e-9)
 lpgred=1-lpg/ref['lpg']; ghgred=1-co2/ref['co2']; nocredit=1-co2/(ref['co2']-ref['ghg']['Landfill methane']*M.DAY)
 return dict(kw=kw,mode=mode,lpg=lpg,ref_lpg=ref['lpg'],q=q,qi=qi.sum(-1),bgq=bgq,qlpg=lpgh.sum(-1),pv=pv,pvi=pvi.sum(-1),pvaux=pv_cart.sum(-1),grid=grid,adgrid=adgrid,gridcart=gridcart,aux=aux,curtail=curtail,gas=gas,gross=gross,gas_use=bg_use,lost=lost,own=own,flare=flare,heat=heat,water=water,digest=digest,waste=w,buffer=buffer,co2=co2,ghg=ghg,cap=cap,adcap=adcap,pv_cap=pvcap,op=opex,refop=refop,fee=fee,npv=npv,lcoe=lcoe_used,lcoe_gross=lcoe,lcoh=npc/(q*M.DAY*ann),cost_meal=npc/(meals*M.DAY*ann),annual_sav=annual,replace8=repl8,replace10=repl10,rlpg=lpgred,rghg=ghgred,nocredit=nocredit,qi_h=qi,bg_h=bgh,lpgh=lpgh,pv_h=pvh,npc=npc,meals=meals)
def check(z):
 for v in [z['q']-z['qi']-z['bgq']-z['qlpg'],z['pv']+z['grid']-z['pvi']-z['aux']-z['curtail'],z['gross']-z['lost']-z['own']-z['gas_use']-z['flare']]:
  assert np.max(np.abs(v))<1e-8
def financial(z,r):
 cf=np.r_[-float(z['cap']),np.repeat(float(z['annual_sav']),M.H)];cf[8]-=z['replace8'];cf[10]-=z['replace10']
 f=lambda rate:sum(cf/(1+rate)**np.arange(len(cf)))
 irr=brentq(f,-.5,1) if f(-.5)*f(1)<0 else np.nan; cum=np.cumsum(cf/(1+r)**np.arange(len(cf))); ids=np.flatnonzero(cum>=0); dp=np.nan
 if len(ids) and ids[0]>0:
  i=ids[0];dp=i-1-cum[i-1]/(cum[i]-cum[i-1])
 return irr,dp, float(z['cap']/z['annual_sav']) if z['annual_sav']>0 else np.nan
def row(z,r=.08):
 keys=['kw','mode','lpg','ref_lpg','q','qi','bgq','qlpg','pv','pvi','pvaux','grid','adgrid','gridcart','aux','curtail','gas','gross','gas_use','lost','own','flare','heat','water','digest','waste','buffer','co2','cap','adcap','pv_cap','op','refop','fee','npv','lcoe','lcoe_gross','lcoh','cost_meal','annual_sav','replace8','replace10','rlpg','rghg','nocredit','npc']
 v={k:z[k] if k=='mode' else float(z[k]) for k in keys};v['irr'],v['discounted_payback'],v['simple_payback']=financial(z,r);return v
def draws(n,seed,year,path,avoid=True):
 p=M.applypath(M.sample(n,seed),year,path);rng=np.random.default_rng(seed+921)
 for k,(lo,mid,hi) in EXTRA_RANGES.items():p[k]=rng.triangular(lo,mid,hi,n)
 if not avoid:p['avoid_cost']=0
 return p
def run():
 p={**M.BASE,**EXTRA}; rows=[]
 for mode in ['owned','shared']:
  for kw in range(0,61):
   z=solve(p,kw,mode);check(z);rows.append(row(z))
 sweep=pd.DataFrame(rows);sweep.to_csv(P/'opt_sweep.csv',index=False)
 candidates=sweep[(sweep.rlpg>=.80)&(sweep.rghg>=.50)]
 # choose fixed capacity by deterministic NPV within explicit constraints; MC independently evaluates chosen size.
 winners=candidates.sort_values('npv',ascending=False).groupby('mode',sort=False).first().reset_index();winners.to_csv(P/'opt_winners.csv',index=False)
 pvrows=[]
 for k in range(1,61):
  ss=M.scalar_summary(M.summary({**M.BASE,'pv_kw':k})); vv=ss.loc['S1'].to_dict();pvrows.append(dict(kw=k,**vv))
 pvonly=pd.DataFrame(pvrows);pvonly.to_csv(P/'opt_pv_only.csv',index=False);print('Best PV-only',pvonly.sort_values('npv',ascending=False).iloc[0][['kw','npv','irr','rlpg','rghg']].to_dict())
 selected=int(winners[winners['mode']=='shared'].kw.iloc[0]); owned=int(winners[winners['mode']=='owned'].kw.iloc[0]); z=solve(p,selected)
 print(winners[['mode','kw','rlpg','rghg','nocredit','npv','irr','cap','op','fee','lcoe','lcoh','simple_payback','discounted_payback']].to_string(index=False)); print('selected',selected)
 # Re-evaluate conservative cases, no avoidance, subsidy, higher contract cost, retrofit NPV-IRR threshold and safety of target.
 checks=[('Base contractual scenario',p),('No avoided waste/transport cash',{**p,'avoid_cost':0}),('Subsidised LPG',{**p,'lpg_price':6333}),('Medium-scale host benchmark (17.2 USD/GJ)',{**p,'contract_usd_gj':17.2}),('Large-scale host benchmark (15 USD/GJ)',{**p,'contract_usd_gj':15}),('Higher contract cost (30 USD/GJ)',{**p,'contract_usd_gj':30}),('80% host gas availability',{**p,'availability':.8}),('75% utilisation',{**p,'util':.75})]
 ci=[]
 for name,pp in checks:ci.append({'stress':name,**row(solve(pp,selected))})
 pd.DataFrame(ci).to_csv(P/'opt_stress.csv',index=False)
 z0=solve({**p,'contract_usd_gj':0},selected); pricezero=z0['npv']/(z['fee']/p['contract_usd_gj']*((1-(1+p['disc'])**-M.H)/p['disc']))
 def irr_at(v):return financial(solve({**p,'contract_usd_gj':v},selected),p['disc'])[0]
 # price at IRR 15% (if applicable); NPV computed at target discounting directly from undiscounted cashflows.
 def n_at(v,r):
  zz=solve({**p,'contract_usd_gj':v},selected);return -zz['cap']+zz['annual_sav']*((1-(1+r)**-M.H)/r)-zz['replace8']/(1+r)**8-zz['replace10']/(1+r)**10
 price15=brentq(lambda v:n_at(v,.15),0,80) if n_at(0,.15)*n_at(80,.15)<0 else np.nan
 noavoid=solve({**p,'avoid_cost':0},selected)
 pd.DataFrame([dict(selected_kw=selected,owned_kw=owned,break_even_contract_usd_gj=pricezero,contract_max_at_15pct_IRR=price15,minimum_avoidable_share=float(max(0,min(1,-noavoid['npv']/(z['npv']-noavoid['npv'])))),annual_ref_waste_and_transport=(z['refop']-noavoid['refop']))]).to_csv(P/'opt_thresholds.csv',index=False)
 # 10,000 common draws per year/path. Mixed LPG subsidy uncertainty preserved; also unsubsidised and full-payment cases.
 mc=[]; sample_data=None
 for year in M.YEARS:
  for path in M.PATHS:
   pp=draws(10000,62026,year,path);zz=solve(pp,selected);check(zz)
   rng_seg=np.random.default_rng(62026+448)
   nonsub=rng_seg.triangular(16000,16000,18333,10000)*M.path_params(year,path)[2]
   # separately test contract-qualified site: explicit, narrower conditional scenario, not fitted likelihood of acquiring a site.
   qualified={**pp,'lpg_price':nonsub,'contract_usd_gj':rng_seg.triangular(15,17.2,20,10000),'availability':rng_seg.triangular(.9,.98,1,10000),'util':rng_seg.triangular(.9,1,1,10000),'avoid_cost':rng_seg.triangular(.8,1,1,10000)}
   for label,p2,z2 in [('mixed',pp,zz),('non_subsidised', {**pp,'lpg_price':nonsub},None),('qualified_medium',qualified,None)]:
    if z2 is None:z2=solve(p2,selected)
    phys=(z2['rlpg']>=.8)&(z2['rghg']>=.5); 
    # IRR>=15% equivalent to NPV at 15% positive for conventional cashflow (can be multiple roots; use hurdle NPV instead of IRR distribution).
    r=.15; hurdle=-z2['cap']+z2['annual_sav']*((1-(1+r)**-M.H)/r)-z2['replace8']/(1+r)**8-z2['replace10']/(1+r)**10
    d=dict(year=year,path=path,segment=label,P_positive=np.mean(z2['npv']>0),P_hurdle15=np.mean(hurdle>0),P_physical=np.mean(phys),P_joint=np.mean(phys&(z2['npv']>0)))
    for metric in ['npv','rlpg','rghg','nocredit','lcoe','lcoh']: 
     for qq,v in zip([5,50,95],np.percentile(z2[metric],[5,50,95])):d[metric+str(qq)]=v
    mc.append(d)
    if year==2030 and path=='Reference' and label=='mixed': sample_data=pd.DataFrame({**{k:np.broadcast_to(v,(10000,)) for k,v in p2.items()},**{k:z2[k] for k in ['npv','rlpg','rghg','nocredit','lcoe','lcoh']}})
 pd.DataFrame(mc).to_csv(P/'opt_mc.csv',index=False);sample_data.to_csv(P/'opt_samples.csv',index=False)
 sen=pd.DataFrame({k:{j:spearmanr(sample_data[j],sample_data[k]).statistic for j in [*M.RANGES,*EXTRA_RANGES]} for k in ['npv','rlpg','rghg','lcoe']});sen.to_csv(P/'opt_sensitivity.csv')
 conv=[]
 for n in [1000,5000,10000,20000]:
  for seed in [62026,62027]:
   zz=solve(draws(n,seed,2030,'Reference'),selected);conv.append(dict(n=n,seed=seed,P_positive=np.mean(zz['npv']>0),P_joint=np.mean((zz['rlpg']>=.8)&(zz['rghg']>=.5)&(zz['npv']>0)),median_NPV=np.median(zz['npv'])))
 pd.DataFrame(conv).to_csv(P/'opt_convergence.csv',index=False)
 # publish input provenance and figures
 desc={'contract_usd_gj':'IEA 2025 Fig 2.5 biomethane production-cost benchmark (approx. small 22, large 15 USD/GJ); proxy of bundled raw-gas + waste service, not actual tariff','cart_cap':'Engineering allowance, electric cart; quote required','cart_en':'On-site logistics allowance, kWh/day','handling':'Incremental handling labour and sorting allowance (IDR/t); not a measured cost','network':'Existing base allowance for conditioned gas distribution/storage; quote required','induction':'Existing base allowance for induction equipment','availability':'Fraction of net gas allocated/available; base 1; uncertainty planning assumption','avoid_cost':'Share of baseline landfill and truck cost that is actually avoidable by combined-service owner; base 1, no-avoid case shown'}
 pd.DataFrame([dict(parameter=k,base=EXTRA[k],low=v[0],mode=v[1],high=v[2],provenance=desc[k]) for k,v in EXTRA_RANGES.items()]).to_csv(P/'opt_parameters.csv',index=False)
 figures(sweep,z,selected,owned,sample_data,pd.DataFrame(mc),sen,ci)
 print(pd.DataFrame(ci)[['stress','npv','irr','rlpg','rghg']]);print(pd.DataFrame(mc).query("path=='Reference'")[['year','segment','P_positive','P_hurdle15','P_joint','npv50']]);print(pd.read_csv(P/'opt_thresholds.csv').to_string(index=False))
def figures(sweep,z,selected,owned,samples,mc,sen,ci):
 plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
 def save(f,n):f.tight_layout();f.savefig(P/(n+'.png'),dpi=220,bbox_inches='tight');plt.close(f)
 fig,ax=plt.subplots(figsize=(7,3.2))
 for mode,col in [('owned','#9d6654'),('shared','#28786e')]:
  x=sweep[sweep['mode']==mode];ax.plot(x.kw,x.npv/1e6,label=mode.capitalize(),c=col);eligible=x[(x.rlpg>=.8)&(x.rghg>=.5)];ax.scatter(eligible.kw,eligible.npv/1e6,s=8,c=col)
 ax.axhline(0,c='black',lw=.8);ax.axvline(selected,c='#28786e',ls=':');ax.set(xlabel='Installed PV capacity (kWp)',ylabel='NPV (million IDR)');ax.legend(title='Solid: all; dots: target feasible');save(fig,'opt_fig1_size')
 fig,ax=plt.subplots(figsize=(7,3.2));ax.stackplot(M.hours,z['lpgh'],z['qi_h'],z['bg_h'],labels=['LPG useful','PV useful','Biogas useful'],colors=['#b7783b','#3d91ad','#54895a']);ax.plot(M.hours,z['pv_h'],c='#293a54',ls='--',label='PV generation');ax.set(xlabel='Representative day hour',ylabel='kWh per hour',xticks=range(0,24,3));ax.legend(ncol=2,fontsize=8);save(fig,'opt_fig2_dispatch')
 fig,axs=plt.subplots(1,2,figsize=(7,3.2));axs[0].hist(samples.npv/1e6,bins=35,color='#438b82');axs[0].axvline(0,ls='--',c='#b0634d');axs[0].set(xlabel='NPV (million IDR)',ylabel='Draws');axs[1].scatter(samples.rlpg*100,samples.rghg*100,s=2,alpha=.15,color='#28786e');axs[1].axvline(80,ls='--',c='#b0634d');axs[1].axhline(50,ls='--',c='#b0634d');axs[1].set(xlabel='LPG reduction (%)',ylabel='GHG reduction (%)');save(fig,'opt_fig3_mc')
 fig,ax=plt.subplots(figsize=(7,3.2));x=mc[(mc.segment=='mixed')];xx=np.arange(len(x));ax.bar(xx-.18,x.P_positive*100,width=.36,label='NPV > 0',color='#3d91ad');ax.bar(xx+.18,x.P_joint*100,width=.36,label='NPV + LPG + GHG targets',color='#28786e');ax.set(xticks=xx,xticklabels=[f'{r.year}\n{r.path[:3]}' for r in x.itertuples()],ylabel='Conditional frequency (%)',ylim=(0,100));ax.legend();save(fig,'opt_fig4_paths')
 fig,ax=plt.subplots(figsize=(7,3.2));v=sen.npv.loc[sen.npv.abs().nlargest(9).index].sort_values();ax.barh(v.index,v,color=np.where(v>0,'#508d71','#b66b55'));ax.set_xlabel('Spearman rho with NPV');save(fig,'opt_fig5_sensitivity')
 # Cost map with contract USD/GJ & avoided cost fraction; actual LPG price base held.
 xx,yy=np.meshgrid(np.linspace(10,35,60),np.linspace(0,1,60));p={**M.BASE,**EXTRA,'contract_usd_gj':xx,'avoid_cost':yy};zz=solve(p,selected)
 fig,ax=plt.subplots(figsize=(7,3.2));im=ax.contourf(xx,yy*100,zz['npv']/1e6,levels=18,cmap='RdYlGn');fig.colorbar(im,ax=ax,label='NPV (million IDR)');ax.contour(xx,yy*100,zz['npv'],levels=[0],colors='black');ax.scatter([AD_PRICE],[100],marker='*',s=100,c='white',edgecolors='black');ax.set(xlabel='Bundled host fee (USD/GJ gross biogas)',ylabel='Avoidable disposal + logistics cash (%)');save(fig,'opt_fig6_boundary')
if __name__=='__main__':run()
