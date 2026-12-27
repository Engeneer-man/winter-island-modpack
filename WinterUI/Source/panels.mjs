import path from 'node:path';
import {Canvas,mix,noise,root,texture} from './pixel.mjs';
import {INK,G,gilt,enamel,stud,diamond,plate,rail,plaque,well,slots,gridFrame,slotRows,rose,braid,finial,arrow} from './enamel.mjs';
export const panels={};
function under(c,y){
 plaque(c,6,y-12,74,12);
 stud(c,74,y-6);
 braid(c,126,y-7,41);
}
function motif(c,x,y,reach){
 for(const s of [-1,1]){
  const X=t=>x+s*t;
  for(let k=0;k<reach;k+=3)c.dot(x,y+s*k,0x651525);
  c.path([x,y+s*8,X(4),y+s*12,x,y+s*16,X(-4),y+s*12,x,y+s*8],G[3]);
  c.line(x,y+s*16,x,y+s*reach,G[2]);
  diamond(c,x,y+s*reach,1,G[4],G[7]);
 }
 rose(c,x,y);
}
function output(c,x,y){
 gridFrame(c,x,y,26,26);
 c.box(x-2,y-2,30,30,G[3],G[2]);
 for(const dx of [-2,27])for(const dy of [-2,27])stud(c,x+dx,y+dy);
}
function inventory(c){
 well(c,25,7,51,72,'input');
 c.rect(26,8,49,70,(i,j)=>mix(0x190e16,0x571423,Math.max(0,1-Math.hypot((i-24)/34,(j-32)/48))));
 c.box(27,9,47,68,0x481323,0x551828);
 for(const a of [-1,1])for(const b of [-1,1]){
  const x=50+22*a, y=43+32*b;
  c.path([x,y+8*-b,x-2*a,y+6*-b,x-2*a,y-2*b,x-6*a,y-2*b,x-8*a,y],0x76202a);
  diamond(c,x-a*4,y-b*4,1,0x7d2229);
 }
 rose(c,49,42,0x711829,2);
 for(const x of [30,69])diamond(c,x,43,2,0x76212b,0x3e101c);
 c.rect(76,8,1,51,(i,j)=>gilt(76,j,3));
 motif(c,86,33,22);
 plaque(c,94,4,65,12);
 diamond(c,164,10,3,G[1]);diamond(c,164,10,2,G[5],G[8]);
 gridFrame(c,97,17,36,36);gridFrame(c,153,27,18,18);
 arrow(c,135,29,16,13);
 // The actual recipe button occupies x104..123 y61..78.
 c.box(103,60,22,20,0x491421,0x742126);
 finial(c,148,66);
 diamond(c,98,70,2,G[2],G[6]);
}
function bench(c){
 plaque(c,25,4,67,12);
 braid(c,132,10,32);
 gridFrame(c,29,16,54,54);
 output(c,119,30);
 arrow(c,90,35,22,15);
 for(let y of [20,62])diamond(c,15,y,3,G[3],G[7]);
 for(let y of [32,54])diamond(c,100,y,1,G[4],G[7]);
 // A low apron to frame the output with no text beneath the item.
 for(const d of [1,-1]){
  for(const off of [1,0])c.path([132+d*18,59+off,132+d*12,59+off,132+d*8,63+off,132+d*3,63+off],off?G[0]:G[4]);
  diamond(c,132+d*16,63,1,G[4],G[6]);
 }
 diamond(c,132,63,3,G[4]);diamond(c,132,63,2,G[0],G[7]);
 c.path([114,26,121,26,124,23,129,23],G[4]);c.path([150,26,143,26,140,23,135,23],G[4]);
 diamond(c,132,22,3,G[4]);diamond(c,132,22,2,G[0],G[7]);
 motif(c,160,43,22);
}
function forge(c){
 plaque(c,30,4,116,12);
 gridFrame(c,55,16,18,18);gridFrame(c,55,52,18,18);
 output(c,111,30);
 finial(c,30,24);
 braid(c,30,61,19);
 arrow(c,79,34,24,16,false);
 fire(c,56,36,false);
 motif(c,155,42,22);
 for(let x of [84,92,100]){diamond(c,x,26,x===92?2:1,G[3],G[6]);diamond(c,x,59,x===92?2:1,G[3],G[6]);}
}
function fire(c,x,y,lit){
 for(let i=0;i<3;i++){
  const k=x+i*5+1;
  let m=i===1?0:3;
  const col=lit?0xfa622c:0x381320;
  c.path([k,y+12,k-1,y+10,k,y+7,k+2,y+5,k+1,y+m],col);
  c.path([k+1,y+12,k+2,y+10,k+2,y+8,k+1,y+6],col);
  c.rect(k,y+8,2,4,lit?0xffbe40:0x5d1824);
  c.line(k,y+11,k+1,y+9,lit?0xfff4a2:G[2]);c.dot(k+1,y+m,lit?G[7]:G[2]);
 }
}
for(const name of ['inventory','crafting_table','generic_54','shulker_box','hopper','dispenser','furnace','blast_furnace','smoker']){
 const height=name==='generic_54'?222:name==='hopper'?133:166, top=height-83;
 const t=texture('container/'+name,(c,list)=>{
  plate(c,0,0,176,height);
  slotRows(c,top);
  if(name!=='inventory')under(c,top);
  switch(name){
  case 'inventory':inventory(c);break;
  case 'crafting_table':bench(c);break;
  case 'generic_54':
  case 'shulker_box': {
   const n=name==='shulker_box'?3:6;
   // The chest renderer draws 17+18*rows pixels, then resumes at row 126.
   plaque(c,6,4,119,12);stud(c,119,10);
   braid(c,147,10,20);
   gridFrame(c,7,17,162,18*n);
   if(name==='generic_54')c.rect(7,126,162,1,(i,_,x,y)=>gilt(x,y,3));
   break;
  }
  case 'hopper':
   plaque(c,6,4,119,12);braid(c,147,10,20);gridFrame(c,43,19,90,18);rose(c,24,27);rose(c,151,27);break;
  case 'dispenser':
   plaque(c,29,4,118,12);gridFrame(c,61,16,54,54);
   for(const x of [32,143])motif(c,x,42,21);break;
  default:forge(c);
  }
  slots(c,list,top);
 });
 panels[name]=t;
 if(['inventory','crafting_table','generic_54','furnace'].includes(name))t.write(path.join(root,'Preview','grid-'+name+'.png'),5,176,height);
}
for(const name of ['smoker','furnace','blast_furnace']){
 texture('sprites/container/'+name+'/burn_progress',c=>{
  const x=79,y=34;
  c.rect(0,0,c.w,c.h,(i,j)=>panels[name].color(x+i,y+j));
  arrow(c,0,0,24,16,true);
 });
 texture('sprites/container/'+name+'/lit_progress',c=>{
  c.rect(0,0,c.w,c.h,(i,j)=>panels[name].color(56+i,36+j));
  fire(c,0,0,true);
 });
}
for(const sz of ['small','large']){
 texture('sprites/container/inventory/effect_background_'+sz,c=>{
  c.rect(0,0,c.w,c.h,INK);plate(c,0,0,c.w,c.h);
  c.rect(4,4,c.w-8,24,0x371320);c.box(3,3,c.w-6,26,G[1],G[3]);
 });
}
const icon=new Canvas(64,64);
plate(icon,0,0,64,64);
diamond(icon,31,31,26,G[2]);diamond(icon,31,31,25,G[6]);diamond(icon,31,31,24,G[0]);diamond(icon,31,31,21,0x611021);
rose(icon,30,30,null,3);
for(const [x,y] of [[10,10],[53,10],[10,53],[53,53]])diamond(icon,x,y,2,G[4],G[7]);
icon.write(path.join(root,'Pack/pack.png'),2);
