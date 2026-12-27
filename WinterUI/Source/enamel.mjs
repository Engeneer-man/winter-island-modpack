import {mix,tint,noise,clamp} from './pixel.mjs';
// Metal, enamel, patina. Irregular plate reflections are shared across seams.
export const INK=0x200f16;
export const G=[0x3e1820,0x652921,0x8c4629,0xac6031,0xd78c47,0xeeb15a,0xffd584,0xffe6a3,0xfff0c4];
const W=[0x360f1d,0x4c1021,0x64131f,0x791723,0x901e28,0xa52a2e,0xb63834,0xd44938];
const gleams=[0,0,0,1,1,1,2,2,2,1,0,0,0,1,0,-1,-1,0,0,1,1,1,1,0,0,-1,-1,-1,0,0,0,0];
export const gilt=(x,y,n=4)=>G[clamp(n+gleams[Math.floor((x+y*0.86+13)/3)%32] + (noise(x,y)>.93?1:0),0,8)];
export function enamel(x,y){
 let a=(x+Math.floor(y*.88))%124;
 let shine=a<8?1:a<20?2:a<23?1:a<28?0:a<34?1:a<62?0:a<74?-1:a<85?0:a<100?1:a<103?2:a<107?1:0;
 const t=(y+1)%84;
 let k=(t<3?1:t<22?4:t<41?3:t<66?2:t<76?3:2)+shine;
 return tint(W[clamp(k,0,7)],Math.floor(noise(x,y)*6)-3);
}
export function stud(c,x,y,large=false) {
 if(large){c.rect(x-2,y-2,5,5,G[0]);c.rect(x-1,y-2,3,5,G[2]);c.rect(x-2,y-1,5,3,G[2]);}
 c.rect(x-1,y-1,3,3,INK);c.rect(x-1,y-1,2,2,G[3]);c.dot(x-1,y-1,G[7]);c.dot(x,y-1,G[5]);c.dot(x-1,y,G[4]);
}
export function diamond(c,x,y,s,col,center){
 for(let j=-s;j<=s;j++)for(let i=-s+Math.abs(j);i<=s-Math.abs(j);i++)c.dot(x+i,y+j,col);
 if(center!=null)c.dot(x,y,center);
}
export function plate(c,x,y,w,h,top=0){
 c.rect(x,y,w,h,(i,j)=>{
  // Match the source silhouette's own stepped corners.
  const a=Math.min(i,w-1-i),b=Math.min(j,h-1-j),u=Math.min(a,b);
  if(u==0||a+b<3)return INK;
  if(u==1)return gilt(i,j,(j===1||i===1)?5:2);
  if(u==2)return gilt(i,j,(j===2||i===2)?3:4);
  if(u==3)return G[0];
  if(u==4)return (i===4||j===4)?0xb53732:0x410d19;
  return enamel(i,j+top);
 });
 // L-shaped corner castings and small punched square rivets
 for(const flipX of [false,true])for(const flipY of [false,true]){
  const fx=i=>x+(flipX?w-1-i:i),fy=j=>y+(flipY?h-1-j:j);
  for(let j=0;j<=10;j++)for(let i=0;i<=10;i++){
   let d=i+j,edge=Math.min(i,j);
   if(edge===0 || d<=2)continue;
   if(d>11||edge>5) continue;
   let t=d===11?0:d===10?2:d===9?4:edge===1?6:d===7?5:3;
   c.dot(fx(i),fy(j),gilt(fx(i),fy(j),t));
  }
  stud(c,fx(4),fy(4));
 }
}
export function rail(c,x,y,w){
 for(let i=0;i<w;i++){
  const t=Math.abs(i-(w>>1));
  c.dot(x+i,y,t<4||t>w/2-4?G[2]:gilt(i,y,3));
  c.dot(x+i,y+1,G[0]);
 }
 diamond(c,x+(w>>1),y,2,G[1]);diamond(c,x+(w>>1),y,1,G[5],G[8]);
}
export function plaque(c,x,y,w,h=12) {
 // Smooth high-value brass behind the game's #404040 text
 c.rect(x,y,w,h,(i,j)=>{
  const d=Math.min(i,w-1-i)+Math.min(j,h-1-j);
  if(d<1)return null;
  if(d==1||i===0||i===w-1)return G[1];
  if(j===0)return gilt(i+x,j+y,5);
  if(j===h-1)return G[2];
  const a=(i+j+7)%48;
  return tint([0xf0be76,0xf5c87d,0xffdb8a,0xf9cf80,0xeebe70,0xf5c678,0xffdb8c,0xf6cb7e][Math.floor(a/6)],j===1?14:j===h-2?-9:0);
 });
}
export function well(c,x,y,w=18,h=w,kind='normal'){
 const hot=kind==='hot'||kind==='out', input=kind==='input';
 const light=hot?5:input?4:3;
 c.rect(x,y,w,h,(i,j)=>{
  const X=x+i,Y=y+j;
  if(j===0||i===0) return (i===0&&j===0)?gilt(X,Y,light+1):gilt(X,Y,light-(i===0?1:0));
  if(j===h-1||i===w-1)return (j===h-1&&i===w-1)?G[1]:G[1];
  if(j===1||i===1)return 0x210e17;
  if(j===h-2)return hot?0x954135:0x75312e;
  if(i===w-2)return hot?0x71302a:0x59222a;
  const shade=Math.round((j/h)*4)*.25;
  return tint(mix(input?0x381c26:0x341822,hot?0x5c2530:input?0x552a31:0x4b2229,shade),i===2||j===2?-5:0);
 });
 if(hot||kind==='input'){
  c.dot(x+1,y,G[6]);c.dot(x,y+1,G[4]);c.dot(x+w-2,y+h-1,G[3]);
 }
}
export function slots(c,list,top=83){
 for(const [x,y,size] of list){
  const kind=size===26?'out':y<top?'input':y===top+58?'hot':'normal';
  well(c,x,y,size,size,kind);
 }
}
export function gridFrame(c,x,y,w,h){
 c.box(x-1,y-1,w+2,h+2,0x320f19,0x280f16);
 c.rect(x,y+h,w,1,(i,j,X,Y)=>gilt(X,Y,4));
 c.rect(x+w,y,1,h+1,(i,j,X,Y)=>gilt(X,Y,3));
}
export function slotRows(c,y){
 gridFrame(c,7,y,162,54);gridFrame(c,7,y+58,162,18);
 rail(c,12,y+56,152);
 for(let i of [3,172]) {stud(c,i,y-1,true);stud(c,i,y+56,true);}
}
// Gilded embroidery, one-pixel winding vine and eight-point rosette.
export function rose(c,x,y,base=null,s=1) {
 const pat=['.......x.......','...x..xxx..x...','..xx..xxx..xx..','.xxxx..x..xxxx.','...xxx.x.xxx...','....xx.x.xx....','.xx...x.x...xx.','xxxxxx.o.xxxxxx','.xx...x.x...xx.','....xx.x.xx....','...xxx.x.xxx...','.xxxx..x..xxxx.','..xx..xxx..xx..','...x..xxx..x...','.......x.......'];
 for(const dy of [1,0])for(let j=0;j<15;j++)for(let i=0;i<15;i++){
  if(pat[j][i]==='.')continue;
  const col=base?(dy?tint(base,-14):base):dy?G[0]:pat[j][i]==='o'?G[8]:gilt(i+x,j+y,j<7?5:4);
  c.rect(x+(i-7)*s,y+(j-7)*s+dy,s,s,col);
 }
}
export function braid(c,cx,cy,len,lum=4){
 // Mirrored leaves, diamonds and over-under crossings.
 for(const d of [1,-1])for(const o of [1,0]){
  const pen=(x,y,lv=lum)=>c.dot(cx+d*x,cy+y+o,o?G[0]:gilt(cx+x,cy+y,lv));
  function line(X,Y,U,V,lv=lum){ let n=Math.max(Math.abs(U-X),Math.abs(V-Y),1);for(let t=0;t<=n;t++)pen(X+Math.round((U-X)*t/n),Y+Math.round((V-Y)*t/n),lv); }
  if(len<11){for(let i=3;i<=len;i++)pen(i,0);continue;}
  let stop=len-6;
  for(let i=3;i<=stop;i++){
   let k=(i-3)%12, y=3-Math.abs(k-6);
   pen(i,y);if(k!==2&&k!==4&&k!==8&&k!==10)pen(i,-y,lum+1);
   if(i!==3 && (k===0||k===6))pen(i,0,lum);
  }
  for(const s of [-1,1]){
   line(stop-1,0,stop+4,s*5);
   line(stop+2,s*2,stop+4,s*4,lum+1);pen(stop+3,s*2);pen(stop+4,s*3);
  }
  line(stop,0,len-1,0);pen(len-3,-1,lum+1);pen(len-3,1);
 }
 diamond(c,cx,cy,3,G[1]);diamond(c,cx,cy,2,G[5]);diamond(c,cx,cy,1,G[1],G[7]);
}
// A small pierced brass rosette between two folded vines.
export function finial(c,cx,cy){
 for(const d of [1,-1]){
   for(const drop of [1,0]){
    const ink=(i,x,y)=>drop?G[0]:gilt(x,y,4);
    const pen=(...points)=>c.path(points.map((p,i)=>i%2===0?cx+d*p:cy+p+drop),ink);
    pen(7,0,12,-5,17,0,12,5,9,2,12,-1,13,0);
    pen(13,-1,19,5,20,5,20,4,18,2,17,2);
    pen(17,0,20,-3,20,-5,19,-5,17,-3,17,-2);
   }
   diamond(c,cx+10*d,cy-7,1,G[4],G[7]);
   diamond(c,cx+10*d,cy+7,1,G[4],G[7]);
 }
 rose(c,cx,cy);
}
export function arrow(c,x,y,w=17,h=13,bright=true) {
 const mid=h>>1;
 for(let j=0;j<h;j++)for(let i=0;i<w;i++){
  const u=w-1-i,v=Math.abs(j-mid);
  if((u>=v && u<=mid)||v<=1 && u>=mid){
    let high=j<mid||j===mid-1;
    c.dot(x+i,y+j+1,INK);
    c.dot(x+i,y+j,bright?gilt(x+i,y+j,high?5:j===mid?4:3):0x431624);
  }
 }
}
