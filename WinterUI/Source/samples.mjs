// Compose independent, nearest-neighbour plates in Minecraft's logical GUI coordinates.
import fs from 'node:fs';
import path from 'node:path';
import {Canvas,mix,root,grid} from './pixel.mjs';
const a=JSON.parse(fs.readFileSync(0,'utf8'));
const glyphs=new Map();
for(const [id,t] of Object.entries(a)){
 t.bytes=Buffer.from(t.bytes,'base64');
 if(t.chars)for(let y=0;y<t.chars.length;y++)for(let x=0;x<16;x++){
  const ch=[...t.chars[y]][x];let width=0;
  for(let i=0;i<8;i++)for(let j=0;j<8;j++)if(t.bytes[((8*y+j)*t.w+8*x+i)*4+3])width=Math.max(i+1,width);
  if(width&&!glyphs.has(ch))glyphs.set(ch,[id,8*x,8*y,width]);
 }
}
let c;
function blit(id,x,y,tx=0,ty=0,w=a[id].w,h=a[id].h,ink=null){
 const {w:W,bytes}=a[id];
 for(let j=0;j<h;j++)for(let i=0;i<w;i++){
  const k=4*((ty+j)*W+tx+i),alpha=bytes[k+3];
  if(!alpha)continue;
  const col=ink??(bytes[k]<<16|bytes[k+1]<<8|bytes[k+2]);
  c.dot(x+i,y+j,alpha===255?col:mix(c.color(x+i,y+j),col,alpha/255));
 }
}
const measure=s=>[...s].reduce((w,ch)=>w+(ch===' '?4:glyphs.get(ch)[3]+1),0);
function text(s,x,y,ink=0x404040){
 for(const ch of s){
  if(ch===' '){x+=4;continue;}
  const [file,u,v,width]=glyphs.get(ch);
  blit(file,x,y,u,v,width,8,ink);x+=width+1;
 }
}
function item(id,x,y,amount=1){
 if(!id)return;
 blit(id,x,y,0,0,16,16);
 if(amount>1){
  const n=String(amount),xx=x+17-measure(n);
  text(n,xx+1,y+10,0x3f3f3f);text(n,xx,y+9,0xffffff);
 }
}
function row(x,y,items){
 items.forEach((v,i)=>{if(v)item(v[0],x+i*18,y,v[1])});
}
function player(y){
 row(8,y,[['stick',14],['spruce_sapling',3],null,['coal',21],['iron_ingot',7],['copper_ingot',12],null,['gold_ingot',3],['emerald',2]]);
 row(8,y+18,[['leather',5],['string',9],['feather',6],null,['redstone',8],null,['clock_00'],null,['spyglass']]);
 row(8,y+36,[['salmon',3],['apple',6],null,null,['campfire'],null,null,['book'],['flint_and_steel']]);
 row(8,y+58,[['iron_axe'],['iron_pickaxe'],['iron_shovel'],['torch',12],['lantern',2],null,['bread',5],['sweet_berries',14],['compass_16']]);
}
function finish(key){
 const output=path.join(root,'Preview','sample-'+key+'.png');
 c.write(output,6);
 console.log('Drawn:',key);
}
function gui(name){c=new Canvas(176,166);blit('container/'+name,0,0,0,0,176,166);text('Инвентарь',8,72);player(84);}
for(const [name,target] of [['Создание',49],['Инвентарь',54],['Печь',24],['Сундук',36]])if(measure(name)!==target)throw Error('Glyph extent '+name+': '+measure(name));
gui('crafting_table');text('Создание',29,6);blit('sprites/recipe_book/button',5,34);
for(let i=0;i<9;i++)item(i===4?'torch':'iron_nugget',30+18*(i%3),17+18*Math.floor(i/3));
item('lantern',124,35);finish('crafting');
gui('furnace');text('Печь',76,6);blit('sprites/recipe_book/button',20,34);
item('raw_gold',56,17,8);item('coal',56,53,11);item('gold_ingot',116,35,4);
blit('sprites/container/furnace/lit_progress',56,39,0,3,14,11);
blit('sprites/container/furnace/burn_progress',79,34,0,0,17,16);finish('furnace');
c=new Canvas(176,167);
blit('container/generic_54',0,0,0,0,176,71);blit('container/generic_54',0,71,0,126,176,96);
text('Сундук',8,6);text('Инвентарь',8,73);player(85);
row(8,18,[['fishing_rod'],['spruce_boat'],['minecart'],null,['lantern',6],['chain',24],['bell'],null,['shears']]);
row(8,36,[['golden_carrot',5],['carrot',18],['baked_potato',7],['wheat',32],null,['cooked_salmon',4],['rabbit_stew'],['bread',11],['honey_bottle',3]]);
row(8,54,[['snowball',12],['amethyst_shard',4],null,null,['red_candle',8],['book',3],['feather',2]]);
finish('chest');
if(a.player) {
 c=new Canvas(176,166);blit('container/inventory',0,0,0,0,176,166);
 text('Создание',97,6);player(84);blit('sprites/recipe_book/button',104,61);
 for(let row=0;row<4;row++){
  const gear=a['gear'+row].bytes,base=a.equipmentBase.bytes;
  for(let i=0;i<16;i++)for(let j=0;j<16;j++){
   const x=8+i,y=8+row*18+j,k=4*(i+16*j);
   if(gear.readUInt32BE(k)!==base.readUInt32BE(4*(x+y*256)))c.dot(x,y,gear.readUIntBE(k,3));
  }
 }
 item('lantern',77,62);item('coal',98,18);item('stick',98,36);item('torch',154,28,4);
 const panel=c;
 c=new Canvas(880,830);
 for(let y=0;y<166;y++)for(let x=0;x<176;x++)
  c.rect(x*5,y*5,5,5,panel.color(x,y),panel.buf[4*(x+y*176)+3]);
 blit('player',26*5,8*5);
 c.write(path.join(root,'Preview','sample-inventory.png'));
 console.log('Drawn: inventory');
}
