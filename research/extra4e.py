from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
P=Path(__file__).resolve().parent; S=P.parent/'study'
base=pd.read_csv(S/'base_results.csv',index_col=0)
opt=pd.read_csv(P/'opt_winners.csv').set_index('mode')
pv=pd.read_csv(P/'opt_pv_only.csv'); pv=pv.loc[pv.npv.idxmax()]
stress=pd.read_csv(P/'opt_stress.csv').set_index('stress')
rows=[]
for name,r,diesel in [('S0 LPG',base.loc['S0'],2.4),('S1 PV 27 kWp',pv,2.4),('S3 separate 40 kWp',base.loc['S3'],0),('S4 own AD 24 kWp',opt.loc['owned'],0),('S5 shared AD 24 kWp',opt.loc['shared'],0),('S5 medium tariff',stress.iloc[3],0)]:
 e=r.pv+r.grid+r.gross+r.lpg*12.8+diesel*9.8
 b=r.pv+r.grid+r.gross*1.04+r.lpg*12.8*1.06+diesel*9.8*1.06
 q=r.q; t0=303.15; bq=q*(1-t0/373.15)
 rows.append(dict(case=name,energy_input_kWh_d=e,useful_heat_kWh_d=q,energy_eff=q/e,exergy_input_kWh_d=b,useful_exergy_kWh_d=bq,exergy_eff=bq/b,exergy_eff_80C=q*(1-t0/353.15)/b,exergy_eff_150C=q*(1-t0/423.15)/b,exergy_eff_180C=q*(1-t0/453.15)/b,NPV_m_IDR=r.npv/1e6,IRR=r.irr,GHG_t_y=r.co2/1000,GHG_reduction=1-r.co2/base.loc['S0','co2'],LPG_reduction=r.rlpg,LCOH=r.lcoh))
d=pd.DataFrame(rows);d.to_csv(P/'four_e.csv',index=False)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,axs=plt.subplots(2,2,figsize=(10,6.1),layout='constrained')
labels=['S0','S1 opt.','S3','S4','S5','S5 medium']; color=['#6e747a','#007ca3','#8395a7','#a56843','#147d72','#238845']
for ax,col,title,scale in [(axs[0,0],'energy_eff','(a) Energy efficiency (%)',100),(axs[0,1],'exergy_eff','(b) Exergy efficiency at 100°C (%)',100),(axs[1,0],'NPV_m_IDR','(c) NPV (million IDR)',1),(axs[1,1],'GHG_t_y','(d) GHG footprint (t CO₂e/year)',1)]:
 v=d[col]*scale; ax.bar(labels,v,color=color,width=.72);ax.set_title(title,loc='left',fontsize=11,fontweight='bold');ax.axhline(0,color='black',lw=.6);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False);ax.tick_params(axis='x',labelrotation=15); ax.margins(y=.18)
 for k,x in enumerate(v):ax.annotate(f'{x:.1f}',(k,x),xytext=(0,3 if x>=0 else -12),textcoords='offset points',ha='center',fontsize=8)
fig.savefig(P/'opt_fig7_4e.png',dpi=250);plt.close(fig)
st=[('Gemah Ripah / AD host',5,5,'AD','Players','Gas availability, contract and digestate'),('Market operator / vendor association',4,5,'MKT','Players','Aggregate demand; enforce collection and service fee'),('Pemkab / DLH / Dinas Perdagangan',5,4,'GOV','Players','Waste service agreement, permits and avoided cost proof'),('Financing cooperative / lender',4,4,'FIN','Players','Validate risk-sharing and financing terms'),('PLN',5,2,'ELEC','Context setters','Check interconnection, metering and tariff'),('ESDM / safety regulator',5,1,'REG','Context setters','Technical compliance and policy alignment'),('Individual vendors',2,5,'FOOD','Subjects','Co-design menus, tariffs and service quality'),('Waste workers',2,4,'WST','Subjects','Training, PPE, wages and role transition'),('Nearby residents',1,4,'HOME','Subjects','Odour, traffic and grievance mechanism'),('UGM / research partners',2,4,'R&D','Subjects','Independent measurement and model review'),('Wider public / nonparticipants',1,1,'PUB','Crowd','Transparent public reporting')]
s=pd.DataFrame(st,columns=['stakeholder','power','interest','identifier','quadrant','engagement']);s.to_csv(P/'stakeholders.csv',index=False)
# Role pictograms (original graphic identifiers, not institutional marks).
fig,ax=plt.subplots(figsize=(11,6.5));ax.set_xlim(0,10);ax.set_ylim(0,6);ax.axis('off')
for x,y,title,col in [(0,3,'SUBJECTS  |  Involve & empower','#e5f0f4'),(5,3,'PLAYERS  |  Manage closely','#dceee6'),(0,0,'CROWD  |  Monitor','#eeeeee'),(5,0,'CONTEXT SETTERS  |  Keep satisfied','#f5ead9')]:
 ax.add_patch(Rectangle((x+.07,y+.07),4.86,2.86,facecolor=col,edgecolor='#667079',lw=.75));ax.text(x+.22,y+2.66,title,fontsize=11,fontweight='bold',va='center',color='#1c3540')
 mapping={'SUBJECTS':'Subjects','PLAYERS':'Players','CROWD':'Crowd','CONTEXT SETTERS':'Context setters'};k=mapping[title.split('  |')[0]]
 for i,(_,r) in enumerate(s[s.quadrant==k].iterrows()):
  yy=y+2.17-i*.49
  ax.add_patch(Circle((x+.47,yy),.215,facecolor='#355a65',edgecolor='none'));ax.text(x+.47,yy,r.identifier,ha='center',va='center',fontsize=6.5,fontweight='bold',color='white')
  ax.text(x+.82,yy,r.stakeholder,va='center',fontsize=10,color='#20323a')
ax.text(5,-.22,'POWER  →   LOW                                      HIGH',ha='center',va='top',fontweight='bold')
ax.text(-.18,3,'INTEREST  →',rotation=90,ha='center',va='center',fontweight='bold');fig.text(.50,.035,'Role identifiers are original pictograms, not official institutional logos or endorsements.',ha='center',fontsize=9,color='#555')
fig.subplots_adjust(left=.08,bottom=.12,right=.98,top=.98);fig.savefig(P/'opt_fig8_stakeholders.png',dpi=250);plt.close(fig)
print(d.to_string(index=False))
