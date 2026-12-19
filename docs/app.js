const rows=[[1,'alpha'],[42,'ember'],[32769,'coral'],[7,'linen'],[65537,'cedar'],[9001,'umber']];
const cap=32768, encoder=new TextEncoder();
const hashSlot=k=>Math.imul(k,2654435761)&(cap-1);
const fnv=bytes=>bytes.reduce((h,b)=>Math.imul(h^b,16777619)>>>0,2166136261);
const u32=n=>Uint8Array.from([n&255,n>>>8&255,n>>>16&255,n>>>24&255]);
const hex=bytes=>[...bytes].map(x=>x.toString(16).padStart(2,'0').toUpperCase()).join(' ');
let offset=8;
const entries=rows.map(([key,value])=>{
 const payload=encoder.encode(value), head=[...u32(key),...u32(payload.length)];
 const r={key,value,offset,payload,checksum:fnv([...head,...payload])};
 offset+=12+payload.length;return r;
});
const slots=new Array(cap);
for(const e of entries){let j=hashSlot(e.key);while(slots[j])j=(j+1)&(cap-1);slots[j]=e;}
const $=id=>document.getElementById(id);
let turn=0;
function traces(key){
 const index=[],scan=[];let pos=hashSlot(key);
 while(slots[pos]&&slots[pos].key!==key){index.push({where:'Slot '+pos,text:'Key '+slots[pos].key+' occupies this slot. Probe next.'});pos=(pos+1)&(cap-1);}
 const hit=slots[pos];
 index.push({where:'Slot '+pos,text:hit?'Match. Offset is '+hit.offset+' bytes.':'Empty slot. Key is absent.'});
 if(hit)index.push({where:'Byte '+hit.offset,text:'Seek directly and read “'+hit.value+'”.',found:true});
 for(const r of entries){
  scan.push({where:'Byte '+r.offset,text:'Key '+r.key+(r.key===key?' matches. Read “'+r.value+'”.':' does not match.'),found:r.key===key});
  if(r.key===key)break;
 }
 if(!hit)scan.push({where:'End of file',text:'No matching key.'});
 const idxReads=hit?1:0, scanReads=hit?scan.length:entries.length;
 return {index,scan,hit,idxReads,scanReads};
}
function show(id,steps){
 const list=$(id);list.replaceChildren();
 if(!steps.length){const li=document.createElement('li');li.className='placeholder';li.textContent='No steps run yet.';list.append(li);return;}
 for(const s of steps){
  const li=document.createElement('li'), w=document.createElement('span');w.className='where';w.textContent=s.where;li.append(w,document.createTextNode(s.text));
  if(s.found)li.className='found';list.append(li);
 }
 if(turn>0)list.scrollTop=list.scrollHeight;
}
function render(){
 const key=Number($('key').value);
 const a=traces(key), max=Math.max(a.index.length,a.scan.length);
 const indexNow=a.index.slice(0,turn),scanNow=a.scan.slice(0,turn);
 show('index-log',indexNow);show('scan-log',scanNow);
 const idxReads=indexNow.some(s=>s.found)?1:0,scanReads=scanNow.filter(s=>s.where.startsWith('Byte')).length;
 $('index-count').textContent=idxReads+' record '+(idxReads===1?'read':'reads');
 $('scan-count').textContent=scanReads+' record '+(scanReads===1?'read':'reads');
 $('status').textContent=turn>=max?(a.hit?'Found key '+key+': '+a.hit.value+'. ':'Key '+key+' is absent. ')+a.idxReads+' indexed vs '+a.scanReads+' sequential record reads.':turn?'Step '+turn+' of '+max+'. Compare memory probes with file reads.':'Start a trace to compare the same lookup two ways.';
 $('step').disabled=turn>=max;$('all').disabled=turn>=max;
 if(a.hit&&indexNow.some(s=>s.found)){$('inspect').value=String(key);inspect();}
}
function inspect(){
 const e=entries.find(r=>r.key===Number($('inspect').value));if(!e)return;
 const fields=[['Key',e.offset,u32(e.key)],['Length',e.offset+4,u32(e.payload.length)],['FNV-1a checksum',e.offset+8,u32(e.checksum)],['Payload',e.offset+12,e.payload]];
 $('fields').replaceChildren(...fields.map(([name,byte,seq])=>{
  const div=document.createElement('article'),h=document.createElement('h3'),p=document.createElement('p'),c=document.createElement('code');
  div.className='field';h.textContent=name;p.textContent='BYTE '+byte+' · '+seq.length+' B';c.className='hex';c.textContent=hex(seq);div.append(h,p,c);return div;
 }));
}
$('inspect').replaceChildren(...entries.map(r=>new Option(r.key+' · '+r.value+' · @'+r.offset,r.key)));
$('inspect').value='65537';$('inspect').addEventListener('change',inspect);
$('step').addEventListener('click',()=>{turn++;render()});
$('all').addEventListener('click',()=>{const a=traces(Number($('key').value));turn=Math.max(a.index.length,a.scan.length);render()});
$('reset').addEventListener('click',()=>{turn=0;render()});
$('key').addEventListener('change',()=>{turn=0;render()});
inspect();render();
