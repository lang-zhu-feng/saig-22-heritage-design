const products=['明信片','帆布袋印区','冰箱贴'],defaults=[[148,100,3,4],[220,260,3,4],[70,50,3,4]]

const names=['净宽','净高','单侧出血','安全内缩']
function fields(vals){
 put('specs',vals.map((vs,i)=>'<fieldset><legend>'+products[i]+'</legend><div class="row">'+vs.map((v,k)=>'<label>'+names[k]+'<input required min="'+[40,40,1,2][k]+'" max="'+[300,300,6,36][k]+'" type="number" aria-label="'+products[i]+names[k]+'" id="s'+i+k+'" value="'+v+'"></label>').join('')+'</div><small id="calc'+i+'"></small></fieldset>').join(''))

}
function specs(){return defaults.map((vs,i)=>vs.map((v,k)=>Number($('s'+i+k).value)))}
function calculate(){
 const errors=specErrors()
 specs().forEach(([w,h,b,s],i)=>{
   const keys=Object.keys(errors).filter(k=>k.startsWith('s'+i))
   txt('calc'+i,keys.length?'':'含出血 '+(w+b*2)+' × '+(h+b*2)+' mm · 安全区 '+(w-2*s)+' × '+(h-2*s))
   for(let k=0;k<4;k++)fieldError('s'+i+k,errors['s'+i+k])
 })
 for(const id of ['theme','revisionNote'])if($(id).hasAttribute('aria-invalid'))fieldError(id,errors[id])
}

const roles={guest:'本机匿名',designer:'设计师',buyer:'顾客',printer:'印厂'}
const statuses={review:'待顾客选款',change:'顾客要求改稿',proof:'待印厂复核',checked:'待印厂确认',approved:'已确认校样',returned:'印厂退回'}
const styles=['拱下日影','满铺砖花','巷口路牌']
const uses=['寄送与收藏 · 留意主题字与裁边','日常携带 · 示意袋身，实尺仅指印区','近距离阅读 · 重点核对小字与四角']
const descriptors=['弧券与日影，适合留白','连续花砖，适合大面积铺陈','街牌与斜线，突出街名']
let state, jobs=[], current, user, flow, editable, revision, busy=false, dirty=false, token, previous, pending=false
let picks=[], product=-1, style=-1, proofItem
const byId=id=>jobs.find(j=>j.id===id)
const badge=j=>j?.flow?'V'+j.flow.rev+' · '+statuses[j.flow.status]:'私稿'
const url=(f,j=current)=>'/file?id='+j.id+'&f='+encodeURIComponent(f)
const short=code=>code?.slice(-2)||'—'
const findItem=code=>current?.items.find(r=>r.code===code)
const asText=arr=>arr.map((v,k)=>products[k]+' '+short(v)).join('　')
const guestOrDesigner=()=>['guest','designer'].includes(user.role)
const fail=e=>e instanceof TypeError||e instanceof SyntaxError?'连接中断。恢复连接后可原样重试，或刷新查看版本。':e.message
function dirtyCheck(){
 say()
 calculate()
 const changed=!!current&&($('theme').value.trim()!==current.theme||+$('tone').value!==(current.tone||0)||JSON.stringify(specs())!==JSON.stringify(current.specs))
 dirty=changed||!current
 txt('hint',changed?'参数已改，画面仍为原稿。请生成新版再下载或送选。':'')
 $('links').hidden=changed
 if(changed)$('stage').querySelectorAll('a[href]').forEach(a=>{a.dataset.url=a.getAttribute('href');a.removeAttribute('href')})
 else $('stage').querySelectorAll('[data-url]').forEach(a=>{a.href=a.dataset.url})
 for(const section of ['stage','handoff','trace'])$(section).inert=changed
 $('gallery').classList.toggle('stale',changed)
 if($('handoff').querySelector('#send')){
  $('handoff').hidden=changed
  dirty=dirty||['buyer','printer','buyerPin','printerPin','note'].some(id=>$(id)?.value)
 }
 if(revision&&$('revisionNote').value)dirty=true
}
$('design').oninput=dirtyCheck
document.querySelectorAll('[data-theme]').forEach(b=>b.onclick=()=>{$('theme').value=b.dataset.theme;dirtyCheck()})
function draftReset(){
 clearErrors($('design'));attached=null
 $('theme').value=current?.theme||'巴公房子'
 $('tone').value=current?.tone||0
 fields(current?.specs||defaults)
 calculate()
 $('revisionNote').value=''
 $('revisionNote').required=revision
 $('revision').hidden=!revision
 txt('editTitle',revision?'改稿 · V'+(flow.rev+1):'制稿参数')
 txt('make',revision?'生成新版并送复选':'生成九份印刷稿')
 txt('hint','')
 $('links').hidden=false
 for(const id of ['stage','handoff','trace'])$(id).inert=false
 $('gallery').classList.remove('stale')
 dirty=false
}
function accountBar(){
 put('account','<span>'+roles[user.role]+' '+esc(user.name)+'</span>'+(user.name?
  (['buyer','printer'].includes(user.role)?'<button id="receiveAccess" onclick="receiver()">接收授权</button>':'')+
  '<button id="notifications" onclick="notifications()">通知 '+(state.unread||'')+'</button><button id="logout" onclick="logout()">退出</button>':
  '<button onclick="authDialog()">登录 / 注册</button>'))
}
function address(id){
 window.history.replaceState(null,'',location.pathname+(id?'#job='+id:''))
}
function expired(){
 $('recovery').hidden=false
 txt('reason','该版本已失效、尚未交接或不属于当前账号。请登入接收账号，或返回工作台从通知中打开。')
}
async function update(id){
 const next=await api('state')
 state=next;user=state.user;jobs=state.jobs
 accountBar()
 put('history','<option value="">'+(guestOrDesigner()?'新建私稿':'选择稿件')+' · '+jobs.length+' 版</option>'+jobs.map((j,i)=>'<option value="'+i+'">'+esc(j.theme)+' · '+badge(j)+' · '+j.id.slice(-5)+'</option>').join(''))
 $('fresh').hidden=!guestOrDesigner()||!jobs.length
 $('history').hidden=!jobs.length
 const first=jobs.filter(j=>j.flow?.events.some(e=>e.seen===0)).sort((a,b)=>b.flow.events.at(-1).seq-a.flow.events.at(-1).seq)[0]||jobs[0]
 if(id && !byId(id)){
  show(null);expired();address(/^[0-9a-f]{16}$/.test(id)?id:null);return
 }
 show(id===''?null:byId(id)||first)
}
const requested=()=>location.hash?location.hash.replace(/^#job=/,''):undefined
$('back').onclick=()=>transact(()=>update())
window.addEventListener('hashchange',()=>transact(()=>update(requested())))
function show(j){
 $('proof').close()
 for(const id of ['proofData','drawing','detail','inbox','trail'])put(id,'')
 proofItem=null
 if(!j)for(const id of ['handoff','rows'])put(id,'')
 $('recovery').hidden=true;address(j?.id)
 current=j; flow=j?.flow
 $('history').value=j?String(jobs.indexOf(j)):''
 const latest=!flow||!jobs.some(t=>t.flow?.series===flow.series&&t.flow.rev>flow.rev)
 revision=!!(flow&&latest&&['change','returned'].includes(flow.status)&&user.role==='designer')
 editable=guestOrDesigner()&&(!flow||revision)
 picks=flow?.picks?.length?[...flow.picks]:['','','']
 product=flow?0:-1;style=-1
 $('sidebar').classList.toggle('sending',!!j&&!flow&&user.role==='designer')
 $('editor').hidden=!editable
 $('trace').hidden=!current
 $('trail').hidden=!flow
 $('handoff').hidden=!current
 $('sidebar').hidden=!editable&&!j
 $('layout').classList.toggle('empty',!editable&&!j)
 $('layout').classList.toggle('revision',revision)
 draftReset()
 txt('eyebrow',current?badge(j)+'　/　'+j.id:'JIANG’AN　/　印作 22')
 txt('heading',j?j.theme:guestOrDesigner()?'老街文创制稿':user.role==='buyer'?'顾客选款':'印厂校样')
 let step=!j&&!editable?(user.role==='printer'?2:1):flow?({review:1,change:0,proof:2,returned:0,checked:2,approved:3})[flow.status]:0
 put('progress',['设计制稿','顾客选款','印厂校样','确认取件'].map((v,k)=>`<div class="${k===step?'active':k<step?'done':''}"><span>${k<step?'✓':'0'+(k+1)}</span> ${v}</div>`).join(''))
 if(!j){
  for(let id of ['links','filters','compare'])put(id,'')
  txt('label',editable?'三套构图':'暂无待办')
  txt('tip',editable?'构图参考 · 输入街巷主题即可生成三种产品的九件稿。':user.role==='buyer'?'点「接收授权」，将代号和接收码交给设计师。收到后可在这里比较九件图案。':'先在「接收授权」签发接收码给设计师。顾客完成选款后，即可复核九件原稿。')
  put('stage',editable?$('samples').innerHTML:`<div class="rack"><h3>接收代号　${esc(user.name)}</h3>保持页面打开，新任务会自动载入。</div>`)
  return
 }
 renderHandoff(latest)
 renderGallery()
 if(flow)timeline()
 $('trace').querySelectorAll(':scope > button').forEach(b=>b.remove())
 if(user.role==='printer')$('trace').insertAdjacentHTML('beforeend','<button class="alt" onclick="$(\'handoff\').scrollIntoView()">返回校样操作 ↑</button>')
}
function timeline(){
 const versions=jobs.filter(j=>j.flow?.series===flow.series)
 const list=versions.map(j=>`<div class="edition"><button class="alt" onclick="jump('${j.id}')">${badge(j)}　${j.id.slice(-5)}</button> <small>${esc(j.theme)} / ${['随主题','松石绿','江水蓝','陶砖红'][j.tone]} · ${j.specs.map((v,k)=>products[k]+' '+v.slice(0,2).join('×')+' +'+v[2]+' / 内留'+v[3]).join(' · ')}</small>
 ${j.flow.events.map(e=>`<p><b>${esc(e.action)}</b>　${esc(e.actor)}　${esc(e.note)}${markLink(e.mark,j.id)} ${e.picks.length?' · '+asText(e.picks):''}　<small>${e.stamp.replace('T',' ')}</small></p>`).join('')}</div>`).join('')
 put('trail','<h2>版本与交接记录</h2>'+list)
}
function jump(id){
 $('messages').close();say();show(byId(id));window.scrollTo(0,0)
}
function renderHandoff(latest){
 let html=''
 if(!flow){
  if(user.role==='guest')html='<h2>本机私稿</h2><p>仅当前浏览器可见。多人协作请先登录设计师，另行制稿。匿名历史不会自动共享。</p>'
  else if(current.tone===undefined)html='旧版私稿仅供查看。请重新生成后送选。'
  else html=`<h2>交给顾客选款</h2><p>请顾客与印厂各自在「接收授权」生成一次性接收码。核对代号后送选，印厂在选款完成后收件。</p>
  ${['buyer','printer'].map(role=>'<div class="pair"><label>'+roles[role]+'代号<input id="'+role+'" autocomplete="off"></label><label>'+roles[role]+'接收码<input id="'+role+'Pin" type="password" autocomplete="off" placeholder="12 位"></label></div>').join('')}${memo('例如请关注冰箱贴字号')}<button id="send" onclick="act('send')">发起选款</button>`
 }else{
  const last=flow.events.at(-1)
  const chosenBy=flow.events.find(e=>e.action==='选款送印')
  html=`<div class="row"><h2>${statuses[flow.status]}</h2><span class="pill right">V${flow.rev}</span></div><small>设计 ${flow.designer}　顾客 ${flow.buyer}　印厂 ${flow.printer}</small>
  <article><b>${last.action} · ${last.actor}</b><div>${esc(last.note)||'见本版清单'}</div>${markLink(last.mark,current.id)}</article>`
  if(chosenBy&&last!==chosenBy&&(chosenBy.note||chosenBy.mark))html+=`<article>顾客意见　${esc(chosenBy.note)}${markLink(chosenBy.mark,current.id)}</article>`
  if(flow.rev>1){
   const old=jobs.find(t=>t.flow?.series===flow.series&&t.flow.rev===flow.rev-1)
   if(old){
    const diff=[]
    if(current.theme!==old.theme)diff.push(esc(old.theme)+' → '+esc(current.theme))
    const tones=['随主题','松石绿','江水蓝','陶砖红']
    if(current.tone!==old.tone)diff.push(tones[old.tone]+' → '+tones[current.tone])
    current.specs.forEach((arr,k)=>arr.forEach((val,t)=>{
     if(val!==old.specs[k][t])diff.push(products[k]+names[t]+' '+old.specs[k][t]+' → '+val+' mm')
    }))
    html+='<p><b>对比 V'+old.flow.rev+'</b><br>'+diff.join('<br>')+'</p>'
   }
  }
  if(!latest){
   const newest=jobs.find(j=>j.flow?.series===flow.series)
   html+=`<p>历史版，已停止流转。</p><button onclick="jump('${newest.id}')">打开最新稿 V${newest.flow.rev}</button>`
  }
  if(flow.picks.length||user.role==='buyer'&&flow.status==='review')html+='<div id="selection"></div>'
  if(user.role==='buyer'&&flow.status==='review'){
   html+=`<p>每种产品选一款，可混搭。点图按尺查看，或在下方说明需要修改的位置。</p>${memo('如冰箱贴 23，改为 80 × 60 mm，单边出血 2 mm')}<button id="pick" onclick="act('pick')">确认选款并送印厂</button><button class="alt" id="change" onclick="act('change')">要求修改</button>`
  }else if(flow.status==='approved'){
   html+=`<p>已锁定三件入选原稿及对应来源表。只用本版打样包，按 100% 输出。</p><button id="final" onclick="downloadFile('proof.zip','打样-V${flow.rev}-${current.id}.zip')">下载打样包 · 3 件</button>`
  }else if(user.role==='printer'&&['proof','checked'].includes(flow.status)){
   html+=`<p>先检查下方九行净尺寸、出血、安全边和像素，再对照入选清单。</p><button id="check" onclick="act('check')">${flow.report.length?'重新复核':'复核九件原稿'}</button>
   ${memo('记录工艺要求或退回原因')}${flow.status==='checked'?`<label><input type="checkbox" id="confirmList"> 已核对本版三件编号、裁口及安全区</label><button id="approve" onclick="act('approve')">确认校样并锁版</button>`:''}<button class="alt" id="return" onclick="act('return')">退回重制</button>`
  }else if(latest)html+=`<p>${revision?'调整参数并说明变化，重新送顾客确认。':'等待'+({review:'顾客选款',proof:'印厂复核文件',checked:'印厂确认校样',returned:'设计师重新制稿',change:'设计师重新制稿'})[flow.status]+'。'}</p>`
 }
 put('handoff',html+'<p id="retryMessage" role="alert" tabindex="-1"></p>')
 if($('selection'))selection()
 $('handoff').oninput=e=>{
  dirty=true;say()
  const id=e.target.id,op=$('send')?'send':$('approve')?'approve':$('pick')?'change':'return'
  if(e.target.hasAttribute('aria-invalid'))fieldError(id,handoffErrors(op)[id])
  if(['buyer','printer'].includes(id))fieldError(id+'Pin')
 }
}
const memo=hint=>`<label>交接意见<textarea id="note" placeholder="${hint}"></textarea></label><div id="marked"></div>`
function selection(){
 put('selection',`<b>本版选款　${picks.filter(Boolean).length} / 3</b>`+picks.map((v,k)=>`<button id="pick${k}" class="alt listpick" onclick="filter(-1,${k});$('label').focus()">${products[k]} <strong>${v?short(v)+' · '+findItem(v).style:'待选 →'}</strong></button>`).join(''))
}
function choose(i){
 const k=i%3
 const correcting=!!$('selection').querySelector('[aria-invalid]')
 picks[k]=current.items[i].code;dirty=true
 selection()
 if(correcting)Object.entries(handoffErrors('pick')).forEach(([id,msg])=>{if(id.startsWith('pick'))fieldError(id,msg)})
 document.querySelectorAll('[data-pick]').forEach(b=>{
  const selected=picks.includes(b.dataset.pick)
  b.setAttribute('aria-pressed',selected);b.textContent=selected?'✓ 已选':'选这款'
  b.closest('.option').classList.toggle('picked',selected)
 })
 const next=picks.findIndex(x=>!x)
 say(next<0?'三款已选齐，可在选款清单核对后送印厂。':'已选 '+products[k]+'，下一件请选'+products[next]+'。')
 if(next>=0){filter(-1,next);$('label').focus({preventScroll:true})}
 else $('pick').focus({preventScroll:true})
 if(innerWidth<=900)(next<0?$('handoff'):$('gallery')).scrollIntoView()
}


function filter(index,k=-1){
 style=index;product=k
 document.querySelectorAll('#stage .set').forEach((el,i)=>{
   el.hidden=k!==-1&&k!==i
   el.querySelectorAll('.option').forEach((opt,t)=>opt.hidden=index!==-1&&index!==t)
 })
 document.querySelectorAll('#filters button').forEach((el,i)=>el.setAttribute('aria-pressed',i-1===index&&k===-1))
 document.querySelectorAll('#compare button').forEach((el,i)=>el.setAttribute('aria-pressed',i===k))
}
function renderGallery(){
 txt('label','同款比选')
 const allow=guestOrDesigner(), selecting=user.role==='buyer'&&flow?.status==='review'
 txt('tip','看净裁后的构图，点图查看裁口与实际尺寸。外观示意仅供选款。')
 put('filters',['全部',...styles].map((name,i)=>`<button class="alt" onclick="filter(${i-1})">${name}</button>`).join(''))
 put('compare',products.map((v,k)=>`<button class="alt" onclick="filter(-1,${k})">${v}</button>`).join(''))
 put('links',`<a class="btn alt" id="sources" href="${url('来源表.csv')}">来源表</a>`+(allow?`<a id="all" class="btn" href="${url('all.zip')}">九件设计档 ↓</a>`:''))
 let html=''
 for(let k=0;k<3;k++){
  const [w,h,b,s]=current.specs[k]
  html+=`<div class="set"><h3>${products[k]}　<small>净 ${w} × ${h} mm　出血 ${b} mm　安全内缩 ${s} mm</small></h3><small>${uses[k]}</small><div class="three">`
  for(let t=0;t<3;t++){
   const i=t*3+k,r=current.items[i],chosen=picks.includes(r.code)
   const width=Math.min(k===1?101:205,(k===2?114:k===1?96:162)*w/h)
   html+=`<div class="option ${chosen?'picked':''}"><b>0${t+1} / ${r.style}</b><small>${descriptors[t]}</small>
   <button class="mock type${k}" onclick="inspect(${i})" aria-label="查看${r.style}${r.product}校样"><span class="crop" style="width:${width}px;aspect-ratio:${w}/${h}">${crop(r)}</span></button>
   <small>编号 ${short(r.code)}　${r.size.join(' × ')} px</small><div class="row"><button class="alt" onclick="inspect(${i})">校样</button>
   ${selecting?`<button data-pick="${r.code}" aria-pressed="${chosen}" onclick="choose(${i})">${chosen?'✓ 已选':'选这款'}</button>`:allow||chosen&&flow?.status==='approved'?`<a href="${url(r.code+'.png')}">PNG ↓</a>`:chosen?'<strong>✓ 入选</strong>':''}</div></div>`
  }
  html+='</div></div>'
 }
 put('stage',html);filter(style,product)
 const report=flow?.report||[]
 txt('checked',report.length?'9 / 9 通过 · 文字在安全区内 · 300 DPI':'设计值 · 300 DPI')
 put('rows',`<table><thead><tr>${['编号 / 产品','净宽×高','出血','安全边','安全区','含出血','像素','核对'].map(t=>'<th>'+t+'</th>').join('')}</tr></thead><tbody>`+
 current.items.map((r,i)=>{
  const [w,h,b,s]=r.spec, item=report[i]
  return `<tr class="${picks.includes(r.code)?'selected':''}"><td><button class="code" onclick="inspect(${i})">${short(r.code)} ${r.product}</button></td><td>${w}×${h}</td><td>${b}</td><td>${s}</td><td>${w-2*s}×${h-2*s}</td><td>${w+2*b}×${h+2*b}</td><td>${(item?.px||r.size).join('×')}</td><td>${item?'✓ 通过':'待核'}</td></tr>`
 }).join('')+'</tbody></table><p>浅绿底标示已选款。点击编号查看完整批次、素材、字库状态与 SHA256。</p>')
}
function crop(r){
 const [w,h,b]=r.spec
 return `<img alt="${r.style}${r.product}" src="${url(r.code+'-view.png')}" style="width:${100*(1+2*b/w)}%;height:${100*(1+2*b/h)}%;left:${-100*b/w}%;top:${-100*b/h}%">`
}
function drawing(real){
 const r=proofItem,[w,h,b,s]=r.spec,width=w+2*b,height=h+2*b
 const box=(inset,c)=>`<i style="inset:${inset/height*100}% ${inset/width*100}%;border-color:${c}"></i>`
 $('guide').setAttribute('aria-pressed',!real);$('scale').setAttribute('aria-pressed',real)
 $('ruler').hidden=!real
 const len=+$('calibration').value
 $('bar').style.width=len+'px'
 put('drawing',real?`<div class="crop" style="width:${len*w/50}px;height:${len*h/50}px">${crop(r)}</div>`:
 `<div style="aspect-ratio:${width}/${height};width:min(100%,${width/height*36}vh)"><img src="${url(r.code+'-view.png')}" alt="印前校样">${box(b,'#e42765')+box(b+s,'#00877f')}</div>`)
 bindDrawing()
}
$('calibration').oninput=()=>drawing(true)
$('guide').onclick=()=>drawing(false)
$('scale').onclick=()=>drawing(true)
function inspect(i,mark){
 const r=current.items[i],[w,h,b,s]=r.spec
 proofItem=r
 $('locator').hidden=!r.sha256
 $('attach').hidden=!($('note')&&($('change')||$('return')))
 clearErrors($('locator'));put('detail','')
 $('mx').max=w;$('my').max=h
 $('mx').value=mark?.x??Math.round(w/2);$('my').value=mark?.y??Math.round(h/2)
 txt('proofTitle',r.style+' · '+r.product+' / '+short(r.code)+'　'+badge(current))
 drawing(false)
 const result=flow?.report[i]
 put('proofData',`<p><strong>红线 · 裁切 ${w} × ${h}</strong>　<b class="safe">绿线 · 安全 ${w-2*s} × ${h-2*s}</b> mm<br>含出血 ${w+2*b} × ${h+2*b} mm · ${r.size.join(' × ')} px · 辅助线仅在预览显示<br>单侧出血 ${b} mm · 安全内缩 ${s} mm ${result?' · 实测 '+result.mm.join(' × ')+' mm':''}</p>
 <b>${r.code}</b>　${esc(r.source)}<br><small>${esc(r.motif||r.style)} · 江岸印作本地工具 · ${esc(current.date)}<br>${esc(current.rights||'详见原批次来源表')}<br>AI 辅助编写 · 右下 AI生成 · PNG iTXt AIGC<br>SHA256　${r.sha256||'详见来源表'}</small>`)
 const button=$('validate')
 button.hidden=!(guestOrDesigner()||flow?.status==='approved'&&picks.includes(r.code))
 button.disabled=false;txt('proofResult',result?'九件复核中此文件通过':'')
 button.onclick=async()=>{
  button.disabled=true
  try {
   txt('proofResult','读取原稿中…')
   const res=await fetch(url(r.code+'.png'))
   if(!res.ok)throw Error()
   const data=await res.blob(), bitmap=await createImageBitmap(data)
   const px=[bitmap.width,bitmap.height];bitmap.close()
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await data.arrayBuffer())),n=>n.toString(16).padStart(2,'0')).join('')
   if(proofItem!==r)return
   const ok=px.join()===r.size.join()&&(!r.sha256||hash===r.sha256)
   txt('proofResult',ok?(r.sha256?'实测像素、SHA256 与配方一致':'像素一致，请与来源表核对 '+hash):'不一致，请暂停打样')
  }catch{if(proofItem===r)txt('proofResult','无法校验，请检查原稿与服务后重试')}
  finally{if(proofItem===r)button.disabled=false}
 }
 $('proof').showModal();$('proof').scrollTop=0
 if(mark)locate()
}


async function transact(fn){
 if(busy)return
 busy=true;say()
 $('layout').inert=true;$('history').disabled=true;$('account').inert=true;$('fresh').disabled=true
 try{await fn()}catch(e){
  $('layout').inert=false
  if(e.fields&&Object.keys(e.fields).length)report(e.fields,$(Object.keys(e.fields).some(id=>$(id)?.closest('#design'))?'design':'handoff'))
  else{
   say(fail(e))
   const failure=$('retryMessage')
   if(failure){
    txt('retryMessage',fail(e)+' 请核对后重试。')
    failure.focus()
   }
   if(editable)txt('hint',fail(e))
   if(/版本|账号已改变|登录状态/.test(e.message))expired()
  }
 }
 finally{busy=false;$('layout').inert=false;$('history').disabled=false;$('account').inert=false;$('fresh').disabled=false}
}
async function downloadFile(file,name){
 return transact(async()=>{save(await api(url(file).slice(1),undefined,true),name);say('已提交下载，请核对文件 '+name)})
}
async function act(op){
 if(report(handoffErrors(op),$('handoff')))return
 const payload={id:current.id,op,identity:user.name,note:$('note')?.value.trim(),picks,mark:attached}
 txt('retryMessage','')
 if(op==='send')Object.assign(payload,{buyer:$('buyer').value,printer:$('printer').value,buyerPin:$('buyerPin').value,printerPin:$('printerPin').value})
 if(op==='approve')payload.confirmed=picks
 const savedNote=$('note')?.value
 await transact(async()=>{
  say(op==='check'?'正在逐件解码原稿，核对来源表、规格与摘要…':'正在保存交接记录…')
  await api('act',payload)
  await update(payload.id)
  if(op==='check'&&$('note')){
    $('note').value=savedNote
    if(payload.mark){
     attached=payload.mark
     put('marked',markLink(attached,current.id)+' <button class="alt" onclick="attached=null;put(\'marked\',\'\')">移除</button>')
    }
    dirty=!!(savedNote||attached)
  }
  say(({send:'已送顾客选款。',pick:'选款已发送印厂，等待校样。',change:'修改意见已交给设计师。',return:'已退回设计师。',check:'9 件文件通过，请核对选款并确认校样。',approve:'已锁版，请下载本版三件打样包。'})[op])
  if(op==='check')$('trace').scrollIntoView({block:'start'})
  else window.scrollTo(0,0)
 })
}
$('design').onsubmit=e=>{
 e.preventDefault()
 if(report(specErrors(),$('design')))return
 transact(async()=>{
  const body={theme:$('theme').value,specs:specs(),tone:+$('tone').value,identity:user.name}
  if(revision)Object.assign(body,{note:$('revisionNote').value.trim(),parent:current.id})
  if(JSON.stringify(body)!==previous){token=crypto.randomUUID();previous=JSON.stringify(body)}
  txt('hint','正在绘制九件原稿、校验编号并打包…')
  $('make').disabled=true;txt('make','制稿中…')
  try{
   const j=await api('new',{...body,token})
   await update(j.id)
   previous=null
   say(body.parent?'改稿已送顾客重新选款。':'九件原稿已生成，点图检查裁切与来源。')
   if(user.role==='designer'&&!body.parent)$('handoff').scrollIntoView({block:'start'})
   else $('gallery').scrollIntoView({block:'start'})
  }finally{$('make').disabled=false;txt('make',revision?'生成新版并送复选':'生成九份印刷稿')}
 })
}
$('credentials').onsubmit=async e=>{
 e.preventDefault()
 if(busy)return
 if(report(authErrors(),$('credentials')))return
 const formData=form('credentials'),path=$('submitAuth').value
 const target=$('recovery').hidden?undefined:requested()
 txt('loginError','')
 busy=true;$('submitAuth').disabled=true
 try{
  await api(path,formData)
  await update(target)
  $('auth').close();$('credentials').reset()
  say(roles[user.role]+'已登录。'+(guestOrDesigner()?'可制稿或打开历史版本。':'新任务请先签发接收码，已有任务请查看通知。'))
 }catch(e){
  if(e.fields&&Object.keys(e.fields).length)report(e.fields,$('credentials'))
  else txt('loginError',fail(e))
 }finally{busy=false;$('submitAuth').disabled=false}
}
function logout(){transact(async()=>{
 await api('logout',{})
 jobs=[];state=null;user={name:'',role:'guest'};show(null);accountBar();put('history','')
 $('credentials').reset()
 await update()
})}
function notifications(){
 const events=jobs.flatMap(j=>(j.flow?.events||[]).filter(e=>e.seen!==null).map(e=>({...e,j}))).sort((a,b)=>b.seq-a.seq)
 put('inbox',events.map(e=>`<button class="alt notice" onclick="jump('${e.j.id}')">${e.seen?'':'● '}${esc(e.j.theme)} · V${e.j.flow.rev}　${e.action}<br><small>${e.actor}　${esc(e.note)}　${e.stamp.replace('T',' ')}</small></button>`).join('')||'暂无通知')
 $('messages').showModal()
 if(state.unread)api('read',{through:state.stamp[1]}).then(()=>{state.unread=0;state.stamp[2]=0;events.forEach(e=>e.j.flow.events.find(x=>x.seq===e.seq).seen=1);accountBar()}).catch(e=>say(fail(e)))
}
$('history').onchange=e=>{say();show(jobs[e.target.value])}
$('fresh').onclick=()=>{say();show(null)}
$('refresh').onclick=()=>transact(()=>update(dirty?undefined:current?.id))
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close())
document.addEventListener('click',e=>{
 const a=e.target.closest('#links a,#stage a')
 if(!a?.hasAttribute('href'))return
 e.preventDefault()
 const params=new URL(a.href).searchParams,f=params.get('f')
 downloadFile(f,f==='all.zip'?current.id+'-九件设计档.zip':f==='来源表.csv'?current.id+'-'+f:f)
})
// Keep in-progress edits on the screen. A version change never silently submits an old draft.
async function watch(){
 if(!state||busy||pending||document.querySelector('dialog[open]'))return
 pending=true
 try{
  const pulse=await api('pulse')
  if(busy||document.querySelector('dialog[open]')||JSON.stringify(state.stamp)===JSON.stringify(pulse.stamp))return
  if(dirty&&user.name===pulse.user.name){say('工作通知有更新。当前输入已保留，点刷新可查看最新版本。');return}
  await transact(async()=>{
   const name=user.name
   const old=current,unread=state.stamp[1]
   await update(name===pulse.user.name&&old?old.id:undefined)
   if(old?.flow&&current?.flow&&old.flow.series===current.flow.series){
    const newest=jobs.find(j=>j.flow?.series===old.flow.series)
    if(newest&&newest.flow.rev>old.flow.rev)show(newest)
   }
   const elsewhere=jobs.find(j=>j.id!==current?.id&&j.flow?.events.some(e=>e.seen===0&&e.seq>unread))
   say(name!==user.name?'登录状态已更改。':elsewhere?'其他稿件有更新，请打开工作通知。':'收到工作更新，已载入最新进度。')
  })
 }catch{if(!busy)say('连接暂时中断，正在重试。已填写的内容会保留。')}finally{pending=false}
}
transact(()=>update(requested()))
setInterval(watch,2000)
$('stage').addEventListener('error',e=>{
 if(e.target.tagName==='IMG')say('预览未载入。请检查连接并刷新，持续失败可退回重制。')
},true)


$('msg').onclick=()=>say()
let noticeTimer
new MutationObserver(()=>{clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>{$('msg').hidden=true},4800)}).observe($('msg'),{childList:true})
