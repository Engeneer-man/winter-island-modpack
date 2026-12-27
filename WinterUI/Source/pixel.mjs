// Native pixel primitives. All dimensions in logical 1:1 texture pixels.
import fs from 'node:fs';
import {deflateSync, crc32} from 'node:zlib';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
export const root = fileURLToPath(new URL('../',import.meta.url));
export const grid = JSON.parse(fs.readFileSync(path.join(root,'Source/grid.json'),'utf8').replace(/^\uFEFF/,''));
const base=path.join(root,'Pack/assets/minecraft/textures');
export const clamp=(n,m=0,M=255)=>Math.max(m,Math.min(M,n));
export const mix=(a,b,t)=> {
  t=clamp(t,0,1);
  const channel=i=>Math.round((1-t)*((a>>i)&255)+t*((b>>i)&255))<<i;
  return channel(0)|channel(8)|channel(16);
};
export const tint=(a,t)=> (clamp((a>>16)+t)<<16)|(clamp(((a>>8)&255)+t)<<8)|clamp((a&255)+t);
export function noise(x,y) {
  let n=Math.imul(x+1583,374761393)+Math.imul(y+319,668265263);
  n=Math.imul(n^(n>>>13),1274126177);
  return ((n^(n>>>16))>>>0)/4294967296;
}
function u32(v){const b=Buffer.alloc(4);b.writeUInt32BE(v>>>0);return b}
function chunk(t,d){
  const payload=Buffer.concat([Buffer.from(t),d]);
  return Buffer.concat([u32(d.length),payload,u32(crc32(payload))]);
}
function png(w,h,bytes){
 const rows=Buffer.alloc((4*w+1)*h);
 for(let y=0;y<h;y++)bytes.copy(rows,(4*w+1)*y+1,4*w*y,4*w*(y+1));
 return Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
  chunk('IHDR',Buffer.concat([u32(w),u32(h),Buffer.from([8,6,0,0,0])])),
  chunk('IDAT',deflateSync(rows,{level:9})),chunk('IEND',Buffer.alloc(0))]);
}
export class Canvas {
 constructor(w,h){ this.w=w;this.h=h;this.buf=Buffer.alloc(w*h*4); }
 dot(x,y,c,a=255){
  if(x<0||x>=this.w||y<0||y>=this.h||c==null)return;
  const i=4*(x+y*this.w);this.buf[i]=c>>16;this.buf[i+1]=(c>>8)&255;this.buf[i+2]=c&255;this.buf[i+3]=a;
 }
 color(x,y){const i=4*(x+y*this.w);return this.buf[i]*65536+this.buf[i+1]*256+this.buf[i+2]}
 rect(x,y,w,h,c,a=255){
  for(let j=0;j<h;j++)for(let i=0;i<w;i++)this.dot(x+i,y+j,typeof c=='function'?c(i,j,x+i,y+j):c,a);
 }
 line(x,y,u,v,c) {
  const d=Math.max(1,Math.abs(u-x),Math.abs(v-y));
  for(let n=0;n<=d;n++){let px=x+Math.round((u-x)*n/d),py=y+Math.round((v-y)*n/d);
    this.dot(px,py,typeof c==='function'?c(n,px,py):c);}
 }
 path(pts,c){for(let i=2;i<pts.length;i+=2)this.line(pts[i-2],pts[i-1],pts[i],pts[i+1],c)}
 box(x,y,w,h,top,bottom=top){
  this.rect(x,y,w,1,top);this.rect(x,y+1,1,h-2,top);
  this.rect(x+w-1,y+1,1,h-2,bottom);this.rect(x,y+h-1,w,1,bottom);
 }
 glyph(x,y,rows,pal,s=1){
  rows.forEach((row,j)=>[...row].forEach((ch,i)=>{if(ch!==' ' && ch!=='.') this.rect(x+i*s,y+j*s,s,s,pal[ch])}));
 }
 write(file,scale=1,w=this.w,h=this.h){
  fs.mkdirSync(path.dirname(file),{recursive:true});
  if(scale===1 && w===this.w && h===this.h)fs.writeFileSync(file,png(w,h,this.buf));
  else{
   const t=new Canvas(w*scale,h*scale);
   for(let j=0;j<h;j++)for(let i=0;i<w;i++)t.rect(i*scale,j*scale,scale,scale,this.color(i,j),this.buf[4*(i+j*this.w)+3]);
   t.write(file);
  }
 }
}
export function texture(s,draw){
 const key='gui/'+s+'.png', info=grid[key];
 if(!info)throw new Error('No matching template for '+key);
 const {w,h,spans,slots,meta}=info;
 const c=new Canvas(w,h);
 draw(c,slots,info);
 // Enforce transparent gutters and demand a painted pixel on every visible texel.
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  if(!spans[y].some(([lo,hi])=>lo<=x&&x<hi))c.dot(x,y,0,0);
  else if(!c.buf[(x+w*y)*4+3])throw new Error(key+' has an unpainted pixel at '+[x,y]);
  else c.buf[(x+w*y)*4+3]=255;
 }
 for(const [index,alpha] of info.translucent)c.buf[4*index+3]=alpha;
 const file=path.join(base,key);c.write(file);
 if(meta && Object.keys(meta).length)fs.writeFileSync(file+'.mcmeta',JSON.stringify(meta,null,2)+'\n');
 return c;
}
