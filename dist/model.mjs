// Browser implementation of research/model.py (final GIVA paper, S0–S3).
export const sum = a=>a.reduce((x,y)=>x+y,0);
export function solve(data,inputs={},kw=40,caseId=3){
 const p={...data.base,...inputs}, {DAY,H,LPG_MEAL,LHV,LHV_CH4,RHO_CH4,GWP}=data.constants;
 const b=caseId===2||caseId===3||caseId===4,v=caseId===1||caseId===3||caseId===4,ev=b&&p.electric_collection!==false;
 const w=p.waste*p.util, meals=p.meals*p.util, refLpg=meals*LPG_MEAL*p.meal_factor/LHV, q=refLpg*LHV*p.eta_lpg;
 const vs=w*p.ts*p.vs,gas=b?vs*p.yield_bg:0,methane=gas*p.ch4,gross=methane*LHV_CH4,lost=gross*p.leak,heat=b?w/1000*p.ad_heat/3.6:0;
 const own=Math.min(gross-lost,heat/p.eta_boiler),heat_gap=Math.max(heat-own*p.eta_boiler,0),gasAvail=Math.max(gross-lost-own,0);
 const pv=v?kw*p.ghi*p.pr:0,adaux=b?w/1000*p.ad_el+heat_gap:0,cart=ev?p.km*p.ev_kwh_km:0,aux=adaux+cart,ah=aux/24;
 const qh=data.load.map(x=>q*x),pv_h=data.solar.map(x=>x*pv),pvAux=pv_h.map(x=>Math.min(x,ah)),grid=sum(pvAux.map(x=>ah-x));
 const pi=pv_h.map((x,i)=>Math.min(Math.max(x-pvAux[i],0),qh[i]/p.eta_ind)),qi_h=pi.map(x=>x*p.eta_ind),residual=qh.map((x,i)=>x-qi_h[i]),r=sum(residual);
 const bgq=Math.min(r,gasAvail*p.eta_bio),gas_use=bgq/p.eta_bio,frac=r>0?bgq/r:0,bg_h=residual.map(x=>x*frac),lpgh=residual.map((x,i)=>x-bg_h[i]),lpg=sum(lpgh)/p.eta_lpg/LHV;
 const flare=Math.max(0,gasAvail-gas_use),curtail=sum(pv_h.map((x,i)=>x-pvAux[i]-pi[i]));
 const water=b?Math.max(0,w*p.ts/.13-w):0,gas_mass=gas*(p.ch4*RHO_CH4+(1-p.ch4)*1.977),digest=b?w+water-gas_mass:0;
 let acc=0;const accum=bg_h.map(x=>acc+=gas_use/24-x/p.eta_bio);const buffer=(Math.max(...accum)-Math.min(...accum))/LHV_CH4/p.ch4;
 const landfill=w*p.ts*p.lf_carbon*p.lf_doc*p.lf_docf*.5*16/12*(1-p.lf_capture)*(1-p.lf_oxid)*GWP,diesel=ev?0:p.km*p.diesel_l_km,landfillOp=w*(.00163*p.diesel_ef+.0028*p.grid_ef);
 const refghg={'LPG':refLpg*LHV*p.lpg_ef,'Grid':0,'PV lifecycle':0,'Methane leakage':0,'Landfill methane':landfill,'Diesel collection':p.km*p.diesel_l_km*p.diesel_ef,'Landfill operation':landfillOp,'Digestate handling':0,'AD infrastructure':0,'EV / cooker infrastructure':0};
 const ghg={'LPG':lpg*LHV*p.lpg_ef,'Grid':grid*p.grid_ef,'PV lifecycle':pv*p.pv_ef,'Methane leakage':methane*p.leak*RHO_CH4*GWP,'Landfill methane':b?0:landfill,'Diesel collection':diesel*p.diesel_ef,'Landfill operation':b?0:landfillOp,'Digestate handling':b?w*p.digest_ef:0,'AD infrastructure':b?w*p.ad_asset_ef:0,'EV / cooker infrastructure':b||v?w*p.other_asset_ef:0};
 const co2=sum(Object.values(ghg))*DAY,refco2=sum(Object.values(refghg))*DAY;
 const adcap=b?52237*16000*(30/200)**.6*p.ad_cap_mult:0,pvcap=v?kw*p.pv_unit:0,evcap=ev?70e6:0,net=b?50e6:0,ind=v?30e6:0,cap=(adcap+pvcap+evcap+net+ind)*(1+(caseId===4?(p.contingency??0):0));
 const fixed=.04*adcap+.015*pvcap+.04*(evcap+net+ind)+(b?p.labour:0);
 const op=DAY*(lpg*p.lpg_price+grid*p.grid_price+diesel*p.diesel_price+w/1000*(b?p.digest_fee:p.waste_fee))+fixed;
 const refop=DAY*(refLpg*p.lpg_price+p.km*p.diesel_l_km*p.diesel_price+w/1000*p.waste_fee),annual_sav=caseId===0?0:refop-op,disc=p.disc,ann=(1-(1+disc)**-H)/disc;
 const r8=.35*evcap+.30*ind,r10=.10*pvcap+.15*adcap,replace8=r8/(1+disc)**8,replace10=r10/(1+disc)**10,npc=cap+op*ann+replace8+replace10,npv=caseId===0?0:refop*ann-npc;
 const lcoe=pv-curtail>1e-9?(pvcap*(1+(caseId===4?(p.contingency??0):0))+.015*pvcap*ann+.10*pvcap/(1+disc)**10)/((pv-curtail)*DAY*ann):null,lcoe_gross=pv>1e-9?(pvcap*(1+(caseId===4?(p.contingency??0):0))+.015*pvcap*ann+.10*pvcap/(1+disc)**10)/(pv*DAY*ann):null;
 const cf=Array.from({length:H+1},(_,i)=>i===0?-cap:annual_sav-(i===8?r8:0)-(i===10?r10:0));
 const f=r=>sum(cf.map((x,i)=>x/(1+r)**i));let lo=-.5,hi=1,irr=null;if(f(lo)*f(hi)<0){for(let i=0;i<80;i++){let m=(lo+hi)/2;if(f(lo)*f(m)>0)lo=m;else hi=m;}irr=(lo+hi)/2;}
 let c=0;const cumulative=cf.map((x,i)=>c+=x/(1+disc)**i),cross=cumulative.findIndex(x=>x>=0);
 const disc_payback=cross>0?cross-1-cumulative[cross-1]/(cumulative[cross]-cumulative[cross-1]):null;
 return {caseId,kw:v?kw:0,lpg,ref_lpg:refLpg,q,qi:sum(qi_h),bgq,qlpg:sum(lpgh),pv,pvi:sum(pi),pvaux:sum(pvAux),grid,aux,adaux,cart,curtail,gas,gross,gas_use,lost,own,flare,heat,heat_gap,vs,water,digest,gas_mass,waste:w,buffer,co2,refco2,cap,adcap,pv_cap:pvcap,op,refop,npv,lcoe,lcoe_gross,lcoh:npc/(q*DAY*ann),cost_meal:npc/(meals*DAY*ann),annual_sav,replace8,replace10,rlpg:1-lpg/refLpg,rghg:1-co2/refco2,nocredit:1-(co2-ghg['Landfill methane']*DAY)/(refco2-landfill*DAY),npc,irr,disc_payback,discounted_payback:disc_payback,pay:annual_sav>0?cap/annual_sav:null,net_ratio:(sum(qi_h)+bgq)/(aux+heat+1e-12),qi_h,bg_h,lpgh,pv_h,ghg,refghg,meals,cf,cumulative,closure:[q-sum(qi_h)-bgq-sum(lpgh),pv+grid-sum(pi)-aux-curtail,gross-lost-own-gas_use-flare],lpgSaved:(refLpg-lpg)*DAY/1000};
}
