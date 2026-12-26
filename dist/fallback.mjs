// Interactive projected Blender fallback on devices without WebGL.
export async function mountFallback(select,getState){
 const proj=await fetch('./assets/projection.json').then(r=>r.json());
 const scene=document.querySelector('#scene'),img=document.querySelector('#fallback'),labels=document.querySelector('#scene-labels'),status=document.querySelector('#scene-status'),host=document.querySelector('#canvasHost');
 host.replaceChildren();labels.replaceChildren();img.style.display='block';status.textContent='Interactive rendering · compatibility mode';
 const help=document.querySelector('.scene-help');help.textContent='Select an asset · +/− to zoom';
 const c=document.createElement('canvas');c.style.pointerEvents='none';host.append(c);const ctx=c.getContext('2d');
 const names={Market:'Market',PV:'Solar PV',Kitchen:'Cooking hub',Digester:'Anaerobic digestion',Waste:'Organic waste',Buffer:'Gas buffer',Cart:'E-cart',Grid:'PLN grid'};
 let zoom=1,draw=true,active='PV',moved=false,dims={w:0,h:0},dirty=true;
 const pins={};for(const [k,name] of Object.entries(names)){const b=document.createElement('button');b.className='asset-pin';b.textContent=name;b.onclick=()=>select(k);b.setAttribute('aria-label','Select '+name);labels.append(b);pins[k]=b;}
 function geometry(){const w=scene.clientWidth,h=scene.clientHeight,ratio=1400/900,iw=Math.min(w,h*ratio)*zoom,ih=iw/ratio;return {w,h,iw,ih,x:(w-iw)/2,y:(h-ih)/2}}
 function place(){const g=geometry();if(!g.w||!g.h)return;dims=g;img.style.transform='scale('+zoom+')';const d=Math.min(devicePixelRatio,2);c.width=g.w*d;c.height=g.h*d;ctx.setTransform(d,0,0,d,0,0);for(const [k,point] of Object.entries(proj.pins)){const p=pins[k],off={Market:[-28,12],PV:[4,-8],Digester:[-38,17],Buffer:[24,-18]}[k]||[0,0],x=g.x+point[0]*g.iw+off[0],y=g.y+point[1]*g.ih+off[1];p.style.left=x+'px';p.style.top=y+'px';p.style.display=x<20||x>g.w-20||y<48||y>g.h-50?'none':'flex';}dirty=true;}
 function set(k){active=k;Object.entries(pins).forEach(([key,p])=>{p.classList.toggle('active',key===k);p.setAttribute('aria-pressed',String(key===k));});}
 const motion=!matchMedia('(prefers-reduced-motion: reduce)').matches;
 function frame(t){requestAnimationFrame(frame);if(document.hidden||!scene.clientWidth||!ctx||(!motion&&!dirty))return;const {w,h,iw,ih,x,y}=dims;ctx.clearRect(0,0,w,h);if(draw){const {z,hour}=getState();const state={pv:z.qi_h[hour],gas:z.bg_h[hour],grid:z.grid,waste:z.waste};for(const f of proj.flows){if(state[f.key]<.00001)continue;ctx.lineWidth=1.8;ctx.strokeStyle=f.color;ctx.globalAlpha=.85;const points=f.points.map(p=>[x+p[0]*iw,y+p[1]*ih]);ctx.beginPath();points.forEach(([a,b],i)=>i?ctx.lineTo(a,b):ctx.moveTo(a,b));ctx.stroke();ctx.globalAlpha=1;for(let i=0;i<points.length-1;i++){let a=points[i],b=points[i+1],v=motion?(t*.0007+i*.25)%1:.5;ctx.fillStyle=f.color;ctx.beginPath();ctx.arc(a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v,3,0,Math.PI*2);ctx.fill();}}}dirty=false;}
 document.querySelector('#zoomIn').onclick=()=>{zoom=Math.min(1.6,zoom+.15);place()};document.querySelector('#zoomOut').onclick=()=>{zoom=Math.max(.75,zoom-.15);place()};document.querySelector('#resetCam').onclick=()=>{zoom=1;place()};new ResizeObserver(place).observe(scene);place();set(active);requestAnimationFrame(frame);return {select:set,toggle(v){draw=v;dirty=true},update(){dirty=true}};
}
