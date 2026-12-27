import {grid,texture,mix,tint,noise} from './pixel.mjs';
import {INK,G,gilt,enamel,stud,diamond,plate,well,rose,braid} from './enamel.mjs';
function button(c,hot,disabled=false,w=c.w,h=c.h){
 const env=disabled?[0x554146,0x44333b,0x382a34,0x30222b,0x3f3037]:hot?[0xd64837,0xad2532,0x9b192a,0x821323,0x9a1f2c]:[0xa93230,0x8c1b27,0x751420,0x5b0d1d,0x701220];
 c.rect(0,0,w,h,(i,j)=>{
   const a=Math.min(i,w-1-i),b=Math.min(j,h-1-j);
   if(a===0||b===0)return hot?G[7]:INK;
   if(a===1||b===1)return disabled?(j===1?0x9c7961:0x684d45):gilt(i,j,j===1||i===1?5:3);
   if(a===2||b===2)return j===2?(hot?G[4]:disabled?0x68504a:0xb44832):G[0];
   const k=Math.floor(Math.min(4,Math.max(0,((j-3)/(h-6))*5)));
   const q=(i+Math.floor(j*1.12))%54;
   let t=q<4?7:q<11?12:q<19?2:q<29?-4:0;
   return tint(env[k],disabled?0:t+Math.floor(noise(i,j)*5)-2);
 });
 // Corners stay inside the vanilla 3-pixel nine-slice end caps.
 if(!disabled && w>=32){
  for(const s of [1,-1]){
   const x=s>0?1:w-2;
   for(const j of [3,h-4]){
    c.dot(x,j,G[6]);c.dot(x+s,j,G[4]);c.dot(x+s,j+(j===3?1:-1),G[6]);
   }
   c.rect(x,6,1,h-12,hot?G[4]:G[2]);c.rect(x+s,6,1,h-12,G[0]);
  }
 }
}
function check(c,x,y,yes) {
 const col=yes?0xb7e895:0xf0644c;
 for(const d of [1,0]){
  const p=d?INK:col;
  if(yes){c.path([x,y+3+d,x+2,y+5+d,x+8,y-1+d],p);c.path([x,y+4+d,x+2,y+6+d,x+8,y+d],p);}
  else for(let j=0;j<2;j++){c.line(x+1,y+d+j,x+7,y+6+d+j,p);c.line(x+1,y+6+d+j,x+7,y+d+j,p);}
 }
}
function book(c,hot){
 button(c,hot);
 c.glyph(3,3,[
 '.....nnnn.....',
 '.nnnnfffen.nn.',
 'nyeeeeneeeeen.',
 'nycyycncyycyn.',
 'nyeeeeneeeeyn.',
 'nycceenccecyn.',
 'nyeeeeneeeeyn.',
 'nycccencccern.',
 'nfffffnfffffn.',
 'nrrrffffrrrrn.',
 '.nnnrrnnnnnn..',
 '....nnn.......'
 ],{n:0x321321,e:0xffe6a8,y:0xe9aa53,c:0xb56631,r:0xbe3929,f:0xffd379});
}
for(const [key,details] of Object.entries(grid)){
 if(!key.startsWith('gui/sprites/widget/'))continue;
 const n=key.split('/').pop().split('.')[0],hot=n.includes('highlighted'),disabled=n.includes('disabled');
 if(n.startsWith('page_') || n==='slot_frame')continue;
 texture('sprites/widget/'+n,c=>{
  const w=c.w,h=c.h;
  if(n.startsWith('text_field')||n.startsWith('slider')&&!n.includes('handle')){
   c.rect(0,0,w,h,(x,y)=>mix(0x1d101a,0x411728,y/h));
   c.box(0,0,w,h,hot?G[7]:G[3],hot?G[5]:G[2]);return;
  }
  if(n.startsWith('slider_handle')||n.startsWith('scroller')){
   c.rect(0,0,w,h,(x,y)=>n.includes('background')?0x321421:gilt(x,y,x<w/2?5:3));
   c.box(0,0,w,h,hot?G[8]:G[0],INK);
   if(n.startsWith('slider_handle')){c.rect(2,3,4,14,hot?0xb92b31:0x721323);diamond(c,3,9,1,G[6],G[8]);}
   return;
  }
  button(c,hot,disabled || n==='tab');
  if(n.startsWith('checkbox')){
   c.rect(4,4,12,12,0x331523);if(n.includes('selected'))check(c,6,6,true);
  } else if(n.startsWith('cross')) check(c,3,3,false);
  else if(n.includes('locked')){
   const col=disabled?0xad8a65:G[6];
   c.path([6,9,6,6,8,4,11,4,13,6,13,n.startsWith('unlocked')?6:9],col);
   c.rect(5,9,10,7,col);c.rect(6,10,8,5,disabled?G[2]:G[4]);c.rect(9,11,2,3,INK);
  }
  if(n.startsWith('tab')&&n.includes('selected'))c.rect(0,22,w,2,G[5]);
 });
}
texture('recipe_book',c=>{
 plate(c,1,1,147,166);
 c.rect(7,7,135,154,0x2b111e);c.box(7,7,135,154,G[1],G[4]);
 c.rect(10,12,101,16,0x1c0c14);c.box(10,12,101,16,G[2],G[3]);
 c.glyph(12,15,['....gggg...','...gffffg..','..gfaeeefg.','..gfeeeefg.','..gfeeeefg.','..gffffffg.','..rgggggg..','.rr........','rr.........'],{g:G[5],a:G[8],e:0x4b7686,f:0x163148,r:0xcd6334});
});
for(const key of Object.keys(grid)){
 if(!key.startsWith('gui/sprites/recipe_book/'))continue;
 const n=key.split('/').pop().split('.')[0],hot=n.includes('highlighted');
 texture('sprites/recipe_book/'+n,c=>{
  const w=c.w,h=c.h;
  if(n.startsWith('button'))book(c,hot);
  else if(n.startsWith('tab')){button(c,n.endsWith('selected'),false,n.endsWith('selected')?35:30,27);}
  else if(n.startsWith('page')){
   c.rect(0,0,w,h,(i,j)=>gilt(i,j,hot?6:4));
  } else if(n.startsWith('slot_')){
   const ok=!n.includes('uncraftable'),many=n.includes('many');
   well(c,0,0,w,h,ok?'hot':'normal');c.box(0,0,w,h,ok?G[5]:0xb7423e,ok?G[2]:0x6d1a26);
   if(many)c.path([3,5,3,3,20,3,20,20,18,20],ok?G[4]:0xae3b39);
  } else if(n.includes('filter')){
   const on=n.includes('enabled');button(c,hot);check(c,4,4,on);
   if(n.includes('furnace')){
    c.rect(14,3,8,10,G[5]);c.rect(15,4,6,3,INK);c.rect(15,8,6,4,INK);
    c.path([16,10,17,9,19,11,20,10],0xe77934);
   } else {
    c.rect(14,3,8,10,G[4]);c.box(14,3,8,10,G[6],G[2]);c.rect(15,6,6,1,G[1]);c.rect(16,3,1,3,G[1]);c.rect(19,3,1,3,G[1]);c.rect(17,8,2,4,G[1]);
   }
  } else if(n==='overlay_recipe') {plate(c,0,0,32,32);c.rect(4,4,24,24,0x3c1220);}
  else {button(c,hot,n.includes('disabled'));c.rect(3,3,w-6,h-6,0x31131e);}
 });
}
function hotbar(c,x,y,n){
 const width=n*20+2;
 c.rect(x,y,width,22,INK);
 c.box(x+1,y+1,width-2,20,G[3],G[2]);
 for(let i=0;i<n;i++){
  const ox=x+1+20*i;
  c.rect(ox+1,y+2,18,18,(a,b)=>mix(0x270f1c,0x561820,b/18),206);
  c.rect(ox,y+1,20,1,(j,_,X,Y)=>gilt(X,Y,4));
  c.rect(ox,y+20,20,1,(j,_,X,Y)=>gilt(X,Y,3));
  c.rect(ox,y+2,1,18,G[2]);c.dot(ox,y+1,G[7]);c.dot(ox+19,y+20,G[5]);
 }
}
texture('sprites/hud/hotbar',c=>hotbar(c,0,0,9));
for(const side of ['left','right'])texture('sprites/hud/hotbar_offhand_'+side,c=>hotbar(c,side==='left'?0:7,1,1));
texture('sprites/hud/hotbar_selection',c=>{
 c.rect(0,0,24,23,G[2]);c.box(0,0,24,23,INK);c.box(1,1,22,21,G[7],G[5]);c.box(2,2,20,19,0xffd36b,0xf39339);
 for(const x of [1,22])for(const y of [1,21])diamond(c,x,y,1,G[6],0xfffff1);
});
for(const prog of [false,true])texture('sprites/hud/experience_bar_'+(prog?'progress':'background'),c=>{
 c.rect(0,0,182,5,INK);
 c.rect(1,1,180,3,(x,y)=>prog?[0xffe290,0xf7ae46,0xca5b27][y]:[0x4b1522,0x772332,0x4d1623][y]);
 for(let x=10;x<182;x+=10)c.rect(x,1,1,3,prog?0xab551f:0x29121a);
});
for(const ambient of [false,true])texture('sprites/hud/effect_background'+(ambient?'_ambient':''),c=>{button(c,ambient);c.rect(3,3,18,18,0x30101d);});
