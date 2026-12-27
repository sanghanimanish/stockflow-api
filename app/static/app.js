const $=id=>document.getElementById(id);
const money=p=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(p/100);
let selected=null, refreshId=0;
async function api(path,method='GET',body){
  const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
  const data=await r.json();
  if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check your input and try again.');
  return data;
}
function cell(row,content){const c=row.insertCell(); if(content instanceof Node)c.append(content);else c.textContent=content??'—';return c;}
function badge(text,warn){const tag=document.createElement('span');tag.className='badge'+(warn?' warn':'');tag.textContent=text;return tag;}
function empty(body,n,message){let r=body.insertRow();let c=cell(r,message);c.colSpan=n;}
async function refresh(){
 const id=++refreshId;
 try{
  const [d,products,moves]=await Promise.all([api('dashboard'),api('products?'+new URLSearchParams({q:$('query').value,low_stock:$('lowOnly').checked})),api('movements')]);
  if(id!==refreshId)return;
  $('products').textContent=d.products;$('units').textContent=d.units;$('value').textContent=money(d.inventory_value_paise);$('low').textContent=d.low_stock;
  $('rows').replaceChildren();$('history').replaceChildren();
  if(!products.length)empty($('rows'),6,'No products match. Add a product to get started.');
  products.forEach(p=>{const r=$('rows').insertRow();[p.name,p.sku,p.category,money(p.price_paise)].forEach(v=>cell(r,v));cell(r,badge(p.stock+(p.stock<=p.reorder_level?' · Low':''),p.stock<=p.reorder_level));const b=document.createElement('button');b.className='quiet';b.textContent='Adjust';b.onclick=()=>{selected=p.id;$('moveTitle').textContent='Adjust '+p.name;$('moveForm').reset();$('moveError').textContent='';$('moveDialog').showModal();};cell(r,b);});
  if(!moves.length)empty($('history'),5,'No stock movements yet.');
  moves.forEach(m=>{const r=$('history').insertRow();cell(r,m.name+' ('+m.sku+')');cell(r,badge(m.kind,m.kind==='OUT'));cell(r,(m.kind==='OUT'?'-':'+')+m.quantity);cell(r,m.note||'—');cell(r,new Date(m.created_at).toLocaleString());});
 }catch(e){if(id===refreshId)$('status').textContent=e.message;}
}
$('new').onclick=()=>{$('addForm').reset();$('addError').textContent='';$('addDialog').showModal()};
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$(b.dataset.close).close());
$('query').oninput=refresh;$('lowOnly').onchange=refresh;$('refresh').onclick=refresh;
function onSubmit(form,error,dialog,submit){form.onsubmit=async e=>{e.preventDefault();const b=form.querySelector('button:not([type=button])');b.disabled=true;$(error).textContent='';try{await submit(Object.fromEntries(new FormData(form)));$(dialog).close();$('status').textContent='Saved successfully.';await refresh();}catch(e){$(error).textContent=e.message;}finally{b.disabled=false;}}}
onSubmit($('addForm'),'addError','addDialog',f=>api('products','POST',{sku:f.sku,name:f.name,category:f.category,price_paise:Math.round(Number(f.price)*100),initial_stock:Number(f.initial_stock),reorder_level:Number(f.reorder_level)}));
onSubmit($('moveForm'),'moveError','moveDialog',f=>api('products/'+selected+'/movements','POST',{...f,quantity:Number(f.quantity)}));
refresh();
