// Exact browser reimplementation of research/model.py & optimize.py, S5 shared AD.
export const sum = a=>a.reduce((x,y)=>x+y,0);
export function solve(data,inputs={},kw=24){
 const p={...data.base,...inputs}, {DAY,H,LPG_MEAL,LHV,LHV_CH4,RHO_CH4,GWP}=data.constants;
 const w=p.waste*p.util, meals=p.meals*p.util, refLpg=meals*LPG_MEAL*p.meal_factor/LHV, q=refLpg*LHV*p.eta_lpg;
 const gas=w*p.ts*p.vs*p.yield_bg,methane=gas*p.ch4,gross=methane*LHV_CH4,lost=gross*p.leak,heat=w/1000*p.ad_heat/3.6;
 const own=Math.min(gross-lost,heat/p.eta_boiler), heatGap=Math.max(heat-own*p.eta_boiler,0), gasAvail=Math.max(gross-lost-own,0)*p.availability;
 const pv=kw*p.ghi*p.pr,adgrid=w/1000*p.ad_el+heatGap,cart=p.cart_en,ah=cart/24;
 const qh=data.load.map(v=>q*v),pv_h=data.solar.map(v=>v*pv),pvCart=pv_h.map(v=>Math.min(v,ah)),gridcart=sum(pvCart.map(v=>ah-v));
 const pi=pv_h.map((v,i)=>Math.min(Math.max(v-pvCart[i],0),qh[i]/p.eta_ind)),qi_h=pi.map(v=>v*p.eta_ind),residual=qh.map((v,i)=>v-qi_h[i]),r=sum(residual);
 const bgq=Math.min(r,gasAvail*p.eta_bio),gas_use=bgq/p.eta_bio,frac=r>0?bgq/r:0,bg_h=residual.map(v=>v*frac),lpgh=residual.map((v,i)=>v-bg_h[i]),lpg=sum(lpgh)/p.eta_lpg/LHV;
 const flare=gross-lost-own-gas_use,curtail=sum(pv_h.map((v,i)=>v-pvCart[i]-pi[i])),grid=adgrid+gridcart,aux=adgrid+cart;
 const water=Math.max(0,w*p.ts/.13-w),digest=w+water-gas*(p.ch4*RHO_CH4+(1-p.ch4)*1.977);
 let acc=0;const accum=bg_h.map(v=>acc+=gas_use/24-v/p.eta_bio);const buffer=(Math.max(...accum)-Math.min(...accum))/LHV_CH4/p.ch4;
 const landfill=w*p.ts*p.lf_carbon*p.lf_doc*p.lf_docf*.5*16/12*(1-p.lf_capture)*(1-p.lf_oxid)*GWP;
 const refghg={'LPG':refLpg*LHV*p.lpg_ef,'Grid':0,'PV lifecycle':0,'Methane leakage':0,'Landfill methane':landfill,'Diesel collection':p.km*p.diesel_l_km*p.diesel_ef,'Landfill operation':w*(.00163*p.diesel_ef+.0028*p.grid_ef),'Digestate handling':0,'AD infrastructure':0,'EV / cooker infrastructure':0};
 const ghg={'LPG':lpg*LHV*p.lpg_ef,'Grid':grid*p.grid_ef,'PV lifecycle':pv*p.pv_ef,'Methane leakage':methane*p.leak*RHO_CH4*GWP,'Landfill methane':0,'Diesel collection':0,'Landfill operation':0,'Digestate handling':w*p.digest_ef,'AD infrastructure':w*p.ad_asset_ef,'EV / cooker infrastructure':w*p.other_asset_ef};
 const co2=sum(Object.values(ghg))*DAY,refco2=sum(Object.values(refghg))*DAY;
 const pvcap=kw*p.pv_unit,cartcap=p.cart_cap,net=p.network,ind=kw>0?p.induction:0,cap=pvcap+cartcap+net+ind;
 const fee=gross*.0036*16000*p.contract_usd_gj*DAY,op=DAY*(lpg*p.lpg_price+gridcart*p.grid_price+w/1000*p.handling)+fee+.015*pvcap+.04*(cartcap+net+ind);
 const refop=DAY*(refLpg*p.lpg_price+p.avoid_cost*(p.km*p.diesel_l_km*p.diesel_price+w/1000*p.waste_fee)),annual_sav=refop-op,disc=p.disc,ann=(1-(1+disc)**-H)/disc;
 const replace8=.35*cartcap+.30*ind,replace10=.10*pvcap+.10*net,npc=cap+op*ann+replace8/(1+disc)**8+replace10/(1+disc)**10,npv=refop*ann-npc;
 const lcoe=pv-curtail>1e-9?(pvcap+.015*pvcap*ann+.10*pvcap/(1+disc)**10)/((pv-curtail)*DAY*ann):null,lcoe_gross=pv>0?(pvcap+.015*pvcap*ann+.10*pvcap/(1+disc)**10)/(pv*DAY*ann):null;
 const cf=Array.from({length:H+1},(_,i)=>i===0?-cap:annual_sav-(i===8?replace8:0)-(i===10?replace10:0));
 const f=r=>sum(cf.map((v,i)=>v/(1+r)**i));let lo=-.5,hi=1,irr=null;if(f(lo)*f(hi)<0){for(let i=0;i<80;i++){let m=(lo+hi)/2;if(f(lo)*f(m)>0)lo=m;else hi=m;}irr=(lo+hi)/2;}
 let c=0;const cumulative=cf.map((v,i)=>c+=v/(1+disc)**i),cross=cumulative.findIndex(v=>v>=0);
 const discounted_payback=cross>0?cross-1-cumulative[cross-1]/(cumulative[cross]-cumulative[cross-1]):null;
 return {kw,lpg,ref_lpg:refLpg,q,qi:sum(qi_h),bgq,qlpg:sum(lpgh),pv,pvi:sum(pi),pvaux:sum(pvCart),grid,adgrid,gridcart,aux,curtail,gas,gross,gas_use,lost,own,flare,heat,water,digest,waste:w,buffer,co2,refco2,cap,adcap:0,pv_cap:pvcap,op,refop,fee,npv,lcoe,lcoe_gross,lcoh:npc/(q*DAY*ann),cost_meal:npc/(meals*DAY*ann),annual_sav,replace8,replace10,rlpg:1-lpg/refLpg,rghg:1-co2/refco2,nocredit:1-co2/(refco2-landfill*DAY),npc,irr,discounted_payback,simple_payback:annual_sav>0?cap/annual_sav:null,qi_h,bg_h,lpgh,pv_h,ghg,refghg,meals,cf,cumulative,closure:[q-sum(qi_h)-bgq-sum(lpgh),pv+grid-sum(pi)-aux-curtail,gross-lost-own-gas_use-flare],lpgSaved:(refLpg-lpg)*DAY/1000};
}
