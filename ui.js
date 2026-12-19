const $=id=>document.getElementById(id),esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;'),form=id=>Object.fromEntries(new FormData($(id))),put=(i,v)=>$(i).innerHTML=v,txt=(i,v)=>$(i).textContent=v;
const say=(m='')=>{txt('msg',m);$('msg').hidden=!m};
async function api(path,args,blob=false){
 const r=await fetch('/'+path,args===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-App':'22'},body:JSON.stringify(args)})
 if(!r.ok){const info=await r.json().catch(()=>({}));throw Object.assign(Error(info.error||'服务暂不可用，请重试。'),{fields:info.fields||{}})}return blob?r.blob():r.json()
}
async function run(f){say();try{return await f()}catch(e){say(e.message||'操作失败，请重试')}}
function save(b,name){let a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000)}
window.addEventListener('unhandledrejection',e=>say('操作未完成，请确认连接后重试。'))

