import numpy as np, pandas as pd, matplotlib.pyplot as plt
from pathlib import Path
from scipy.stats import spearmanr
from scipy.optimize import brentq
from matplotlib.patches import FancyBboxPatch
P=Path(__file__).resolve().parent; P.mkdir(exist_ok=True)
# All quantities per representative day unless annualised. Real IDR 2025 planning assumptions.
# Diaries Table 9 printed averages; eggs, chicken, noodles, boiled water (kcal/input cooking instance).
menu=pd.DataFrame({'dish':['Fried egg','Fried chicken','Noodles','Boiled water'], 'LPG_kcal_instance':[244.62,256.74,151.6,398.49], 'ind_kcal_instance':[67.381,132.17,132.03,108.38], 'instances_equiv_per_meal':[.5/2,.5/2,1/2,.3/2]})
menu['LPG_kWh_meal']=menu.LPG_kcal_instance*menu.instances_equiv_per_meal/860
menu['ind_kWh_meal']=menu.ind_kcal_instance*menu.instances_equiv_per_meal/860
menu['LPG_kg_meal']=menu.LPG_kcal_instance*menu.instances_equiv_per_meal/12000
menu['LPG_LHV_kWh_meal']=menu.LPG_kg_meal*12.8
menu.to_csv(P/'menu.csv',index=False)
# Recover observed LPG mass using diary 12,000 kcal/kg convention, then convert with LHV 12.8 kWh/kg.
# Source recipe energy averages are observational and not paired per portion; use published WBT efficiencies to enforce same useful heat service.
LPG_MEAL=(menu.LPG_kcal_instance*menu.instances_equiv_per_meal).sum()/12000*12.8
BASE=dict(meals=1000,waste=300,ts=.28,vs=.96,yield_bg=.35,ch4=.569,leak=.02,ad_el=29,ad_heat=295,eta_lpg=.48,eta_bio=.55,eta_ind=.80,eta_boiler=.8,pv_kw=40,ghi=4.73,pr=.78,km=20,ev_kwh_km=.20,diesel_l_km=.12,grid_ef=.87,lpg_price=16000,grid_price=1444.7,diesel_price=13000,pv_unit=13e6,ad_cap_mult=1,disc=.08,labour=60e6,waste_fee=150000,digest_fee=100000,util=1,meal_factor=1,lf_capture=.285,lf_oxid=.25,lf_doc=.88,lf_docf=.84,lf_carbon=.50,pv_ef=.04,lpg_ef=.25,diesel_ef=3.2,digest_ef=.03,ad_asset_ef=.015,other_asset_ef=.01)
# Input sampling bounds, triangular min/base/max; scenario assumptions not fitted distributions.
RANGES=dict(ts=(.14,.28,.46),vs=(.65,.96,.98),yield_bg=(.18,.35,.70),ch4=(.50,.569,.62),leak=(.01,.02,.08),ad_el=(4.2,29,73.9),ad_heat=(2.6,295,406.8),eta_lpg=(.42,.48,.55),eta_bio=(.45,.55,.65),eta_ind=(.7,.8,.9),ghi=(4.5,4.73,5.77),pr=(.70,.78,.85),km=(10,20,40),ev_kwh_km=(.12,.20,.30),lpg_price=(6333,16000,18333),grid_price=(1200,1444.7,1900),pv_unit=(12e6,13e6,15e6),ad_cap_mult=(.65,1,1.6),disc=(.05,.08,.12),labour=(40e6,60e6,90e6),waste_fee=(0,150000,300000),digest_fee=(50000,100000,250000),util=(.65,1,1),meal_factor=(.7,1,1.4),lf_capture=(0,.285,.6),lf_oxid=(.1,.25,.55),lf_doc=(.4,.88,1),lf_docf=(.36,.84,.92),lf_carbon=(.18,.50,.58),pv_ef=(.02,.04,.08),lpg_ef=(.22,.25,.30),digest_ef=(.01,.03,.12),ad_asset_ef=(.005,.015,.04),other_asset_ef=(.003,.01,.03))
# Each planning year independent conditional future project (15 year evaluation horizon, fixed real-year cost; no forecast probability weights).
YEARS={2030:(.87,1,1),2035:(.60,.9,1.1),2045:(.30,.75,1.2)} # grid ef, PV cost, LPG price multipliers (illustrative policy scenarios)
PATHS={'Conservative':(1.2,1.1,.85),'Reference':(1,1,1),'Accelerated':(.65,.8,1.15)}
H=15; DAY=365; LHV=12.8; LHV_CH4=9.94; RHO_CH4=.716; GWP=27
# 24 h normalised typical load: three daily cooking windows; not metered. PV clear-day sinusoidal, no weather history.
hours=np.arange(24); load=(.20*np.exp(-.5*((hours-7)/1.3)**2)+.45*np.exp(-.5*((hours-11.5)/1.6)**2)+.35*np.exp(-.5*((hours-18)/1.5)**2)); load/=load.sum()
solar=np.maximum(0,np.sin(np.pi*(hours-6)/12)); solar/=solar.sum()

def solve(p,case):
    # scalar or vector, broadcast arrays. Cases 0 LPG, 1 PV, 2 AD, 3 PV-AD.
    b=case in (2,3); v=case in (1,3); ev=b and p.get('electric_collection',True); a=lambda k:np.asarray(p[k]); w=a('waste')*a('util'); meals=a('meals')*a('util'); ref=meals*LPG_MEAL*a('meal_factor')+0*w; q=ref*a('eta_lpg')+0*w;
    vs=w*a('ts')*a('vs'); gas=vs*a('yield_bg') if b else np.zeros_like(vs); methane=gas*a('ch4'); gross=methane*LHV_CH4; lost=gross*a('leak'); heat=w/1000*a('ad_heat')/3.6 if b else 0*w; own=np.minimum(gross-lost,heat/a('eta_boiler')); heat_gap=np.maximum(0,heat-own*a('eta_boiler')); # heat deficit supplied by grid resistance (included below)
    gas_avail=np.maximum(0,gross-lost-own); aux=w/1000*a('ad_el')+(a('km')*a('ev_kwh_km') if ev else 0)+heat_gap if b else 0*w
    pv=a('pv_kw')*a('ghi')*a('pr')+0*w if v else 0*w
    qh=q[...,None]*load; pvh=pv[...,None]*solar; ah=np.broadcast_to(np.asarray(aux)[...,None]/24,qh.shape); pvaux=np.minimum(pvh,ah); grid=(ah-pvaux).sum(-1); pvi=np.minimum(np.maximum(pvh-pvaux,0),qh/a('eta_ind')[...,None]); qi=pvi*a('eta_ind')[...,None]; residual=qh-qi; residual_total=residual.sum(-1); bgq=np.minimum(residual_total,gas_avail*a('eta_bio')); gas_use=bgq/a('eta_bio'); frac=np.divide(bgq,residual_total,out=np.zeros_like(bgq),where=residual_total>0); bgh=residual*frac[...,None]; lpgh=residual-bgh; lpg=lpgh.sum(-1)/a('eta_lpg')/LHV; curtail=(pvh-pvaux-pvi).sum(-1); flare=np.maximum(0,gas_avail-gas_use)
    gasdraw=bgh/a('eta_bio')[...,None]; # buffer swing with uniform net gas generation after heat needs, gas surplus flared uniformly
    acc=np.cumsum(gas_use[...,None]/24-gasdraw,axis=-1); buffer=(acc.max(-1)-acc.min(-1))/(LHV_CH4*a('ch4')); 
    # wet mass accounting: mixed waste + added water to 13% TS (source [6]); gas mass via normal volumes and 1.977 kg/m3 CO2. Residue by difference; no evaporation model.
    water=np.maximum(0,w*a('ts')/.13-w) if b else 0*w; gas_mass=gas*(a('ch4')*RHO_CH4+(1-a('ch4'))*1.977); digest=w+water-gas_mass if b else 0*w
    # lifetime emissions attributed to one year's waste (not landfill calendar-year inventory). no landfill energy credit; disposal operations included.
    landfill_ch4=w*a('ts')*a('lf_carbon')*a('lf_doc')*a('lf_docf')*.5*16/12*(1-a('lf_capture'))*(1-a('lf_oxid')) if not b else 0*w
    diesel=a('km')*a('diesel_l_km') if not ev else 0*w
    landfill_op=w*(.00163*a('diesel_ef')+.0028*a('grid_ef')) if not b else 0*w
    ghg={'LPG':lpg*LHV*a('lpg_ef'),'Grid':grid*a('grid_ef'),'PV lifecycle':pv*a('pv_ef'),'Methane leakage':methane*a('leak')*RHO_CH4*GWP,'Landfill methane':landfill_ch4*GWP,'Diesel collection':diesel*a('diesel_ef'),'Landfill operation':landfill_op,'Digestate handling':w*a('digest_ef') if b else 0*w,'AD infrastructure':w*a('ad_asset_ef') if b else 0*w,'EV / cooker infrastructure':w*a('other_asset_ef') if b or v else 0*w}
    co2=sum(ghg.values())*DAY
    # capex: AD benchmark scales 200 m3/d plant to design capacity 30m3/d at 0.6 scaling (not vendor quote). extra network, EV, induction. Design capacity fixed despite uncertain actual yield.
    adcap=52237*16000*(30/200)**.6*a('ad_cap_mult') if b else 0*w; pv_cap=a('pv_kw')*a('pv_unit') if v else 0*w; ev_cap=70e6 if ev else 0; distribution=50e6 if b else 0; induction=30e6 if v else 0; cap=adcap+pv_cap+ev_cap+distribution+induction+0*w
    fixed=(.04*adcap+.015*pv_cap+.04*(ev_cap+distribution+induction)+(a('labour') if b else 0)); op=DAY*(lpg*a('lpg_price')+grid*a('grid_price')+diesel*a('diesel_price')+w/1000*(a('digest_fee') if b else a('waste_fee')))+fixed
    refop=DAY*(ref/LHV*a('lpg_price')+a('km')*a('diesel_l_km')*a('diesel_price')+w/1000*a('waste_fee'));
    ann=(1-(1+a('disc'))**(-H))/a('disc'); repl8=(.35*ev_cap+.3*induction)/(1+a('disc'))**8; repl10=(.10*pv_cap+.15*adcap)/(1+a('disc'))**10; pv_repl=.1*pv_cap/(1+a('disc'))**10; npc=cap+op*ann+repl8+repl10; npv=refop*ann-npc; lcoe=np.divide(pv_cap+.015*pv_cap*ann+pv_repl,(pv-curtail)*DAY*ann,out=np.full_like(pv,np.nan,dtype=float),where=(pv-curtail)>1e-9); lcoe_gross=np.divide(pv_cap+.015*pv_cap*ann+pv_repl,pv*DAY*ann,out=np.full_like(pv,np.nan,dtype=float),where=pv>1e-9); lcoh=npc/(q*DAY*ann); annual_sav=refop-op; pay=np.divide(cap,annual_sav,out=np.full_like(annual_sav,np.nan,dtype=float),where=annual_sav>0); 
    return dict(lpg=lpg,ref_lpg=ref/LHV,q=q,qi=qi.sum(-1),bgq=bgq,qlpg=lpgh.sum(-1),pv=pv,pvi=pvi.sum(-1),pvaux=pvaux.sum(-1),grid=grid,aux=aux,curtail=curtail,gas=gas,gross=gross,gas_use=gas_use,lost=lost,own=own,flare=flare,heat=heat,heat_gap=heat_gap,vs=vs,waste=w,water=water,gas_mass=gas_mass,digest=digest,buffer=buffer,co2=co2,ghg=ghg,cap=cap,adcap=adcap,pv_cap=pv_cap,op=op,refop=refop,npv=npv,lcoe=lcoe,lcoe_gross=lcoe_gross,lcoh=lcoh,cost_meal=npc/(meals*DAY*ann),pay=pay,annual_sav=annual_sav,replace8=repl8,replace10=repl10,lpgh=lpgh,qi_h=qi,bg_h=bgh,pv_h=pvh,aux_h=ah,meals=meals,renew=(qi.sum(-1)+bgq)/q,rlpg=1-lpg/(ref/LHV),net_ratio=(qi.sum(-1)+bgq)/(aux+heat+1e-12),npc=npc)

def summary(p):
    out=[solve(p,i) for i in range(4)]; co=out[0]['co2'];
    for x in out: x['rghg']=1-x['co2']/co
    return out

def scalar_summary(out):
    keys=['lpg','ref_lpg','q','qi','bgq','qlpg','pv','pvi','pvaux','grid','aux','curtail','gas','gross','gas_use','lost','own','flare','heat','heat_gap','vs','waste','water','gas_mass','digest','buffer','co2','cap','adcap','pv_cap','op','refop','npv','lcoe','lcoe_gross','lcoh','cost_meal','pay','annual_sav','replace8','replace10','renew','rlpg','rghg','npc']
    d=pd.DataFrame([{k:float(x[k]) for k in keys} for x in out],index=['S0','S1','S2','S3'])
    # Supplemental IRR and discounted payback for base discount rate. Not used in Monte Carlo.
    if np.isclose(BASE['disc'],.08):
        for c,row in d.iterrows():
            if c=='S0':continue
            cf=np.r_[-row.cap,np.repeat(row.annual_sav,H)]
            cf[8]-=row.replace8*1.08**8;cf[10]-=row.replace10*1.08**10
            fun=lambda r:np.sum(cf/(1+r)**np.arange(H+1))
            d.loc[c,'irr']=brentq(fun,-.5,1) if fun(-.5)*fun(1)<0 else np.nan
            cum=np.cumsum(cf/1.08**np.arange(H+1));cross=np.flatnonzero(cum>=0)
            if len(cross) and cross[0]>0:
                i=cross[0];d.loc[c,'disc_payback']=i-1+(-cum[i-1])/(cum[i]-cum[i-1])
    return d

def path_params(year,path):
    ef,pv,lpg=YEARS[year]; a,b,c=PATHS[path]; return ef*a,pv*b,lpg*c

def sample(n,seed):
    rng=np.random.default_rng(seed); d={**BASE};
    for k,(lo,mo,hi) in RANGES.items(): d[k]=rng.triangular(lo,mo,hi,n)
    return d

def applypath(d,year,path):
    ef,pv,lpg=path_params(year,path); return {**d,'grid_ef':ef,'pv_unit':d['pv_unit']*pv,'lpg_price':d['lpg_price']*lpg}

def metrics(p):
    s=summary(p); x=s[3]; return x

def run():
    out=summary(BASE); df=scalar_summary(out); df.to_csv(P/'base_results.csv'); print(df.T.round(3).to_string());
    # test closure and degenerate config
    for x in out:
        assert np.max(abs(x['q']-x['qi']-x['bgq']-x['qlpg']))<1e-9
        assert np.max(abs(x['pv']+x['grid']-x['pvi']-x['aux']-x['curtail']))<1e-9
        assert np.max(abs(x['gross']-x['lost']-x['own']-x['gas_use']-x['flare']))<1e-9
    assert np.isclose(out[3]['waste']+out[3]['water'],out[3]['digest']+out[3]['gas_mass'])
    gh=pd.DataFrame([{k:float(v)*DAY/1000 for k,v in x['ghg'].items()} for x in out],index=df.index); gh.to_csv(P/'ghg.csv')
    x=out[3]; y=out[0]; subsidy=scalar_summary(summary({**BASE,'lpg_price':6333})); lowlf=scalar_summary(summary({**BASE,'lf_capture':.95,'lf_oxid':.55})); subsidy.to_csv(P/'subsidy.csv'); lowlf.to_csv(P/'high_capture.csv'); scalar_summary(summary({**BASE,'electric_collection':False})).to_csv(P/'diesel_collection.csv')
    # Alternate no landfill methane credit: same waste services but zero differential methane, not a different actual treatment inventory.
    nocredit=1-x['co2']/(y['co2']-y['ghg']['Landfill methane']*DAY)
    slope=(y['lpg']-x['lpg'])*DAY*((1-(1+BASE['disc'])**(-H))/BASE['disc']); be=BASE['lpg_price']-x['npv']/slope
    print('No methane credit GHG reduction',nocredit,'break even price',be)
    pd.DataFrame([{'no_landfill_methane_credit_reduction':nocredit,'break_even_LPG_IDR_kg':be,'NPV_subsidy':subsidy.loc['S3','npv'],'renew_synergy':df.loc['S3','rlpg']-df.loc['S1','rlpg']-df.loc['S2','rlpg'],'NPV_synergy':df.loc['S3','npv']-df.loc['S1','npv']-df.loc['S2','npv']}]).to_csv(P/'diagnostics.csv',index=False)
    # Monte Carlo common draws across pathways, no probability weights across pathways.
    draws=sample(10000,42026); rows=[]; cases=[]
    for year in YEARS:
        for path in PATHS:
            p=applypath(draws,year,path); zz=summary(p); xx=zz[3];
            for c,z in enumerate(zz):
                vals={k:np.percentile(z[k],[5,50,95]) for k in ['npv','rlpg','rghg','lcoe','lcoh'] if not (k=='lcoe' and c in (0,2))};
                jd=(z['rlpg']>=.8)&(z['rghg']>=.5); row=dict(year=year,path=path,case=f'S{c}',P_NPV=float(np.mean(z['npv']>0)),P_LPG=float(np.mean(z['rlpg']>=.8)),P_GHG=float(np.mean(z['rghg']>=.5)),P_joint=float(np.mean(jd)),P_all=float(np.mean(jd&(z['npv']>0))))
                for k,vs in vals.items():
                    for i,qt in enumerate([5,50,95]):row[k+str(qt)]=vs[i]
                cases.append(row)
                if c==3:rows.append(row)
    pd.DataFrame(cases).to_csv(P/'mc_all_cases.csv',index=False); mc=pd.DataFrame(rows);mc.to_csv(P/'mc_summary.csv',index=False)
    p=applypath(draws,2030,'Reference'); z=metrics(p); raw=pd.DataFrame({**{k:np.broadcast_to(v,(10000,)) for k,v in p.items()},**{k:z[k] for k in ('npv','rlpg','rghg','lcoe','lcoh')}}); raw.to_csv(P/'mc_2030_reference.csv',index=False)
    # convergence independent replicate & sample prefixes for joint, financial, median NPV
    conv=[]
    for n in [1000,5000,10000,20000]:
        for seed in [42026,42027]:
            zz=metrics(applypath(sample(n,seed),2030,'Reference'));conv.append(dict(n=n,seed=seed,p_joint=np.mean((zz['rlpg']>=.8)&(zz['rghg']>=.5)),p_npv=np.mean(zz['npv']>0),median_npv=np.median(zz['npv'])))
    pd.DataFrame(conv).to_csv(P/'convergence.csv',index=False)
    sen=pd.DataFrame({k:{j:spearmanr(raw[j],raw[k]).statistic for j in RANGES} for k in ['npv','rlpg','rghg','lcoe']}); sen.to_csv(P/'rank_sensitivity.csv');
    local=[]
    for k in ['lpg_price','pv_unit','yield_bg','ad_cap_mult','util','labour','disc','meal_factor','leak','ad_heat','ghi','km']:
        lo,mid,hi=RANGES[k]; aa=metrics({**BASE,k:lo}); bb=metrics({**BASE,k:hi});local.append(dict(parameter=k,low=lo,high=hi,npv_low=aa['npv'],npv_high=bb['npv'],lcoe_low=aa['lcoe'],lcoe_high=bb['lcoe'],renew_low=aa['rlpg'],renew_high=bb['rlpg']))
    pd.DataFrame(local).to_csv(P/'local_sensitivity.csv',index=False)
    figures(out,df,gh,mc,raw,sen,pd.DataFrame(local));print(mc[['year','path','P_NPV','P_joint','P_all','npv50','rlpg50','rghg50']].round(3).to_string(index=False))

def figures(out,df,gh,mc,raw,sen,local):
    plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#263746','axes.titleweight':'bold','figure.dpi':170}); colors=['#b7783b','#3d91ad','#54895a','#1a5550']; names=df.index
    def save(fig,name): fig.tight_layout();fig.savefig(P/(name+'.png'),dpi=220,bbox_inches='tight',facecolor='white');plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,2.6)); ax.axis('off');boxes=[(.04,.63,'Organic residues\n300 kg/d'),(.29,.63,'AD + conditioning\nGas buffer'),(.55,.63,'Biogas stove\nUseful heat'),(.04,.17,'PV rooftop\n40 kWp'),(.29,.17,'Dispatch + EV\nAuxiliary loads'),(.55,.17,'Induction\nUseful heat'),(.79,.40,'Equivalent meals\nLPG backup')];
    for i,(xx,yy,t) in enumerate(boxes): ax.add_patch(FancyBboxPatch((xx,yy),.19,.2,boxstyle='round,pad=.015',facecolor='#e5efed',edgecolor='#51766f'));ax.text(xx+.095,yy+.1,t,ha='center',va='center',fontsize=8)
    for a,b in [(0,1),(1,2),(3,4),(4,5),(2,6),(5,6)]:xx,yy,_=boxes[a];xx2,yy2,_=boxes[b];ax.annotate('',xy=(xx2,yy2+.10),xytext=(xx+.19,yy+.10),arrowprops=dict(arrowstyle='->',color='#476860',lw=1.4))
    ax.text(.39,.95,'Waste services: landfill reference vs AD + digestate handling',ha='center',fontsize=9);save(fig,'fig1_flow')
    fig,axs=plt.subplots(1,2,figsize=(7,3.15)); ax=axs[0]; bot=np.zeros(4)
    for key,col,lab in [('qlpg',colors[0],'LPG'),('qi',colors[1],'PV-induction'),('bgq',colors[2],'Biogas')]: ax.bar(names,df[key],bottom=bot,label=lab,color=col);bot+=df[key].values
    ax.set_ylabel('Useful cooking heat (kWh/day)');ax.legend(fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.15),ncol=2); ax=axs[1];ax.bar(names,df.lpg,color=colors);ax.set_ylabel('LPG consumption (kg/day)');
    for i,v in enumerate(df.lpg):ax.text(i,v+.3,f'{v:.1f}',ha='center',fontsize=8)
    save(fig,'fig2_energy')
    x=out[3];fig,ax=plt.subplots(figsize=(7,3.1));ax.stackplot(hours,x['lpgh'],x['qi_h'],x['bg_h'],labels=['LPG useful heat','PV-induction useful heat','Biogas useful heat'],colors=colors[:3],alpha=.86);ax.plot(hours,x['pv_h'],color='#293a54',linestyle='--',label='PV electricity');ax.set(xlabel='Hour of representative day',ylabel='Energy per 1-hour interval (kWh)',xticks=range(0,24,3));ax.legend(ncol=2,fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.23));save(fig,'fig3_dispatch')
    fig,axs=plt.subplots(1,2,figsize=(7,3));axs[0].bar(names,df.npv/1e6,color=colors);axs[0].axhline(0,c='black',lw=.7);axs[0].set_ylabel('Incremental NPV (million IDR)');axs[1].bar(names,df.cost_meal,color=colors);axs[1].set_ylabel('Levelised system cost (IDR/meal)');save(fig,'fig4_economics')
    fig,axs=plt.subplots(1,2,figsize=(7,3.2));axs[0].hist(raw.npv/1e6,bins=35,color='#427f83',alpha=.9);axs[0].axvline(0,color='#a85136',ls='--');axs[0].set(xlabel='NPV (million IDR)',ylabel='Draws');axs[1].scatter(raw.rlpg*100,raw.rghg*100,s=2,alpha=.16,c='#2a7771');axs[1].axvline(80,color='#a85136',ls='--');axs[1].axhline(50,color='#a85136',ls='--');axs[1].set(xlabel='LPG displacement (%)',ylabel='GHG reduction (%)');save(fig,'fig5_mc')
    fig,ax=plt.subplots(figsize=(7,3.4));bot=np.zeros(4);palette=['#c08c54','#778da8','#e6bb55','#b75457','#8269a3','#7c7c7c','#b8b8b8','#7aab79','#265e5a','#8bb6c4'];
    for i,k in enumerate(gh.columns):ax.bar(names,gh[k],bottom=bot,label=k,color=palette[i]);bot+=gh[k].values
    ax.set_ylabel('Annual attributable GHG (t CO₂e)');ax.legend(ncol=3,fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.15));save(fig,'fig6_ghg')
    fig,axs=plt.subplots(1,2,figsize=(7,3.7)); top=sen.npv.abs().nlargest(7).index;vals=sen.loc[top,'npv'].sort_values();axs[0].barh(vals.index,vals,color=np.where(vals>0,'#508d71','#b66b55'));axs[0].set_xlabel('Spearman rho: NPV');top=sen.lcoe.abs().nlargest(7).index;vals=sen.loc[top,'lcoe'].sort_values();axs[1].barh(vals.index,vals,color=np.where(vals>0,'#508d71','#b66b55'));axs[1].set_xlabel('Spearman rho: delivered PV LCOE');save(fig,'fig7_sensitivity')
    fig,ax=plt.subplots(figsize=(7,3.2));labels=[f'{r.year}\n{r.path[:3]}' for r in mc.itertuples()];xx=np.arange(len(labels));ax.bar(xx-.2,mc.P_joint*100,width=.4,label='LPG + GHG targets',color=colors[2]);ax.bar(xx+.2,mc.P_all*100,width=.4,label='Targets + NPV > 0',color=colors[3]);ax.set(xticks=xx,xticklabels=labels,ylabel='Conditional probability (%)',ylim=(0,100));ax.legend(fontsize=8);save(fig,'fig8_pathways')
    fig,ax=plt.subplots(figsize=(7,3.5));order=local.assign(width=abs(local.npv_high-local.npv_low)).nlargest(8,'width').sort_values('width');base=float(df.loc['S3','npv'])/1e6;left=np.minimum(order.npv_low,order.npv_high)/1e6;right=np.maximum(order.npv_low,order.npv_high)/1e6;ax.barh(order.parameter,right-left,left=left,color='#7ea9a1');ax.axvline(base,c='#233b48',ls='--',label='Reference NPV');ax.axvline(0,c='#a85136',lw=.8);ax.set_xlabel('NPV (million IDR), one-at-a-time bounds');ax.legend(fontsize=8);save(fig,'fig9_tornado')
    # 2D NPV/target decision map for LPG price and waste throughput (fixed menu size, plant not resized, design screening only)
    w,p=np.meshgrid(np.linspace(100,400,60),np.linspace(6000,35000,60)); zz=metrics({**BASE,'waste':w,'lpg_price':p});fig,ax=plt.subplots(figsize=(7,3.4));im=ax.contourf(w,p/1000,zz['npv']/1e6,levels=16,cmap='RdYlGn');fig.colorbar(im,ax=ax,label='NPV (million IDR)');
    if np.min(zz['npv'])<0<np.max(zz['npv']):ax.contour(w,p/1000,zz['npv'],levels=[0],colors='black',linewidths=1.3)
    if np.min(zz['rlpg'])<.8<np.max(zz['rlpg']):ax.contour(w,p/1000,zz['rlpg'],levels=[.8],colors='navy',linestyles='--')
    ax.scatter([BASE['waste']],[BASE['lpg_price']/1000],marker='*',s=130,c='white',edgecolors='black');ax.set(xlabel='Wet waste (kg/day; fixed installed plant)',ylabel='LPG price (thousand IDR/kg)');save(fig,'fig10_breakeven')
if __name__=='__main__':run()
