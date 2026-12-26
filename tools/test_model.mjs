import fs from 'node:fs';import {solve} from '../dist/model.mjs';
const data=JSON.parse(fs.readFileSync(new URL('../dist/assets/data.json',import.meta.url))),tests=JSON.parse(fs.readFileSync(new URL('python_truth.json',import.meta.url)));let n=0,max=0;
function test(a,b,k){if(a===null||b===null){if(a!==b)throw Error(k+' null mismatch');return;}if(typeof b==='number'){const err=Math.abs(a-b)/Math.max(1,Math.abs(b));max=Math.max(max,err);if(err>1e-8)throw Error(k+': '+a+' vs '+b);n++;}else if(Array.isArray(b))b.forEach((v,i)=>test(a[i],v,k+' '+i));else if(typeof b==='object')Object.entries(b).forEach(([kk,v])=>test(a[kk],v,k+' '+kk));}
for(const t of tests){const a=solve(data,t.inputs,t.kw,t.caseId);for(const [k,v] of Object.entries(t.expected)){if(k==='mode')continue;test(a[k],v,k)}if(a.closure.some(v=>Math.abs(v)>1e-8))throw Error('closure')}
console.log('PASS',tests.length,'Python cases,',n,'number checks, max normalized error',max)
