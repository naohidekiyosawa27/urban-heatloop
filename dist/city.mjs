import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
export async function mountCity(select, getState){
 const host=document.querySelector('#canvasHost'),labels=document.querySelector('#scene-labels'),status=document.querySelector('#scene-status');
 const scene=new T.Scene(), camera=new T.PerspectiveCamera(36,1,.1,350);
 camera.position.set(68,61,76);
 let renderer;try{renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'high-performance'});}catch(e){status.textContent='WebGL unavailable · Blender render';return null;}
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.26;renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;host.append(renderer.domElement);renderer.domElement.setAttribute('aria-label','3D district model; use asset buttons to select');renderer.domElement.tabIndex=0;
 const controls=new OrbitControls(camera,renderer.domElement);controls.target.set(0,0,0);controls.enableDamping=true;controls.minDistance=51;controls.maxDistance=185;controls.maxPolarAngle=Math.PI*.47;controls.minPolarAngle=.19;controls.update();controls.saveState();controls.listenToKeyEvents(renderer.domElement);
 scene.add(new T.HemisphereLight(0xe7f8ff,0x708468,2.35));let sun=new T.DirectionalLight(0xffe2bf,3.05);sun.position.set(-40,58,29);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.camera.left=-55;sun.shadow.camera.right=55;sun.shadow.camera.top=45;sun.shadow.camera.bottom=-45;sun.shadow.camera.far=150;sun.shadow.bias=-.0005;scene.add(sun);const fill=new T.DirectionalLight(0xd9f4ef,.75);fill.position.set(40,22,-30);scene.add(fill);
 const asset=await new GLTFLoader().loadAsync('./assets/district.glb');
 scene.add(asset.scene);asset.scene.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true}});
 const info={Market:['Market',[-7,5,-5]],PV:['Solar PV',[-7,5.3,-10]],Kitchen:['Cooking hub',[6,5.7,.6]],Digester:['Anaerobic digestion',[30,6.7,-11]],Waste:['Organic waste',[27,3.5,2]],Buffer:['Gas buffer',[28,4,-17]],Cart:['E-cart',[4,2.6,9]],Grid:['PLN grid',[13,4,18]]};
 const pins={};for(const [key,[name,point]] of Object.entries(info)){const el=document.createElement('button');el.className='asset-pin';el.dataset.asset=key;el.innerHTML='<i></i>'+name;el.setAttribute('aria-label','Select '+name);el.addEventListener('click',()=>select(key));labels.append(el);pins[key]={el,v:new T.Vector3(...point)}}
 const flowDefs=[
 {key:'pv',points:[[-7,4.6,-4],[-7,.6,4],[6,.6,4],[6,3.3,.6]],color:0xe8b94e},
 {key:'gas',points:[[30,5,-11],[28,3,-17],[16,1,-17],[12,1,-1],[6,3,.6]],color:0x4ec0d8},
 {key:'waste',points:[[-7,1,3],[-7,.6,9],[17,.6,9],[17,.6,2],[27,1,2]],color:0x518fe0},
 {key:'grid',points:[[13,2,18],[13,.6,10],[6,.6,10],[6,3,.6]],color:0xad94dc}
 ];
 const flows=flowDefs.map(d=>{const curve=new T.CatmullRomCurve3(d.points.map(p=>new T.Vector3(...p)),false,'centripetal');const group=new T.Group();const tube=new T.Mesh(new T.TubeGeometry(curve,70,.095,6,false),new T.MeshBasicMaterial({color:d.color,transparent:true,opacity:.65}));group.add(tube);const balls=Array.from({length:8},()=>{const o=new T.Mesh(new T.SphereGeometry(.20,8,8),new T.MeshBasicMaterial({color:d.color}));group.add(o);return o;});scene.add(group);return {curve,balls,group,key:d.key,tube}});
 let draw=true,motion=!matchMedia('(prefers-reduced-motion: reduce)').matches,active='PV',raf=0,dirty=true;const raycaster=new T.Raycaster(),pointer=new T.Vector2();let down=[0,0];
 renderer.domElement.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY]});
 renderer.domElement.addEventListener('pointerup',e=>{if(Math.hypot(e.clientX-down[0],e.clientY-down[1])>6)return;const r=renderer.domElement.getBoundingClientRect();pointer.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);raycaster.setFromCamera(pointer,camera);for(const hit of raycaster.intersectObject(asset.scene,true)){let o=hit.object;while(o){if(info[o.name]){select(o.name);return;}o=o.parent;}}});
 function resize(){const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();dirty=true;}
 new ResizeObserver(resize).observe(host);resize();controls.addEventListener('change',()=>{dirty=true;});
 function selectAsset(key){active=key;Object.entries(pins).forEach(([k,p])=>{p.el.classList.toggle('active',k===key);p.el.setAttribute('aria-pressed',String(k===key));});dirty=true;}
 function tick(t){raf=requestAnimationFrame(tick);if(document.hidden||host.clientWidth===0)return;const st=getState(),z=st.z;if(!z)return;controls.update();if(!motion&&!dirty)return;const f={pv:z.qi_h[st.hour],gas:z.bg_h[st.hour],grid:z.grid,waste:z.waste};flows.forEach(o=>{o.group.visible=draw&&f[o.key]>.00001;if(o.group.visible)o.balls.forEach((m,i)=>m.position.copy(o.curve.getPointAt(((motion?t*.000075:0)+i/8)%1)));});renderer.render(scene,camera);
 for(const [key,p] of Object.entries(pins)){const v=p.v.clone().project(camera);const off={Market:[-28,12],PV:[4,-8],Digester:[-30,14],Buffer:[22,-15]}[key]||[0,0];p.el.style.left='calc('+((v.x*.5+.5)*100)+'% + '+off[0]+'px)';p.el.style.top='calc('+((-v.y*.5+.5)*100)+'% + '+off[1]+'px)';p.el.style.display=v.z>1||Math.abs(v.x)>.98||Math.abs(v.y)>.92?'none':'flex';}dirty=false;}
 document.querySelector('#zoomIn').onclick=()=>{camera.position.lerp(controls.target,.13);controls.update();dirty=true;};
 document.querySelector('#zoomOut').onclick=()=>{camera.position.sub(controls.target).multiplyScalar(1.15).add(controls.target);controls.update();dirty=true;};
 document.querySelector('#resetCam').onclick=()=>{controls.reset();dirty=true};
 document.querySelector('#fallback').style.display='none';status.textContent='Interactive 3D · select an asset';selectAsset(active);requestAnimationFrame(tick);
 return {select:selectAsset,toggle(v){draw=v;dirty=true},update(){dirty=true}};
}
