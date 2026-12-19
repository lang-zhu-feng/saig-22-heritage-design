// Keep feedback next to the affected field. Errors from the service use the same IDs.
function fieldError(id,message=''){
 const input=$(id)
 if(!input)return
 let el=$('err-'+id)
 if(!message){
  el?.remove()
  input.removeAttribute('aria-invalid')
  input.removeAttribute('aria-describedby')
  return
 }
 if(!el){
  el=document.createElement('small');el.id='err-'+id;el.className='fieldError'
  if(input.closest('fieldset'))input.closest('fieldset').append(el)
  else (input.closest('label')||input).after(el)
 }
 input.setAttribute('aria-invalid','true')
 input.setAttribute('aria-describedby',el.id)
 el.textContent=message
}
function clearErrors(scope){
 scope.querySelectorAll('[aria-invalid]').forEach(el=>fieldError(el.id))
}
function report(errors,scope){
 clearErrors(scope)
 const ids=Object.keys(errors)
 if(!ids.length)return false
 for(const id of ids)fieldError(id,errors[id])
 const first=scope.querySelector('[aria-invalid]')
 const info='请修正 '+ids.length+' 项。'+(first?errors[first.id]:errors[ids[0]])
 if(scope.id==='credentials')txt('loginError',info)
 else if(scope.id!=='locator')say(info)
 else txt('detail',info)
 first?.focus({preventScroll:true})
 first?.scrollIntoView({block:'center'})
 return true
}
const nameOK=v=>/^[a-z][a-z0-9_-]{2,19}$/i.test(v.trim())&&!/\d{7}/.test(v)
const nameHelp='代号用英文字母开头，3–20 位，可含短数字、下划线、短横线，避免连续七位数字。'
function authMode(join){
 clearErrors($('credentials'));txt('loginError','')
 $('roleLabel').hidden=!join
 $('enter').setAttribute('aria-pressed',!join)
 $('join').setAttribute('aria-pressed',join)
 $('submitAuth').value=join?'register':'login'
 txt('submitAuth',join?'注册并登录':'登录')
 $('password').autocomplete=join?'new-password':'current-password'
}
$('join').onclick=()=>authMode(true)
$('enter').onclick=()=>authMode(false)
function authDialog(){
 authMode(false);$('auth').showModal();$('alias').focus()
}
$('auth').onclose=()=>{$('password').value='';clearErrors($('credentials'))}
function authErrors(){
 const errors={},pw=$('password').value
 if(!nameOK($('alias').value))errors.alias=nameHelp
 if([...pw.trim()].length<8||[...pw].length>96)errors.password='请输入 8–96 位独立口令，首尾空格不计入最低长度。'
 return errors
}
function receiver(){
 txt('toWhom',roles[user.role]+' · '+user.name)
 txt('issued','');$('receive').showModal()
}
$('issue').onclick=async()=>{
 $('issue').disabled=true
 try{
  const result=await api('invite',{identity:user.name})
  if($('receive').open){
   put('issued','<b id="pin">'+esc(result.code)+'</b><br>有效至 '+new Date(result.expires*1000).toLocaleTimeString())
   txt('issue','重新生成')
  }
 }catch(e){txt('issued',fail(e))}
 finally{$('issue').disabled=false}
}
$('receive').onclose=()=>txt('issued','')
function noteError(value,needed){
 const msg=value.trim()
 if(needed&&!msg)return '请说明改动或需要修改的产品、位置及要求。'
 if([...msg].length>180||/\p{Nd}{7}|@|\0/u.test(msg))return '请填写 180 字以内的制稿要求，去掉联系方式和连续七位数字。'
}
function specErrors(){
 const errors={}
 const theme=$('theme').value.trim()
 if(!/^[a-zA-Z0-9一-龥 ·]{1,12}$/.test(theme)||/\d{7}/.test(theme)||!/[a-zA-Z0-9一-龥]/.test(theme))errors.theme='主题需 1–12 字，含汉字、英文或数字，可加空格或间隔号，避免连续七位数字。'
 const msg=noteError($('revisionNote').value,true)
 if(revision&&msg)errors.revisionNote=msg
 specs().forEach((values,i)=>{
  const [w,h,b,s]=values,valid=[w,h].every(n=>Number.isInteger(n)&&n>=40&&n<=300)
  const max=[300,300,6,valid?Math.floor(Math.min(w,h)*12/100):36]
  $('s'+i+'3').max=max[3]
  values.forEach((v,k)=>{
   const min=[40,40,1,2][k]
   if(!Number.isInteger(v)||v<min||v>max[k])errors['s'+i+k]=products[i]+names[k]+'请填 '+min+'–'+max[k]+' mm 的整数。'
  })
  if(valid&&(100*w<65*h||100*w>180*h))errors['s'+i+'0']=products[i]+'宽高比须为 0.65–1.8，按当前净高请将净宽改为 '+Math.max(40,Math.ceil(65*h/100))+'–'+Math.min(300,Math.floor(180*h/100))+' mm。'
 })
 return errors
}
function handoffErrors(op){
 const errors={}
 if(op==='send'){
  for(const role of ['buyer','printer']){
   if(!nameOK($(role).value))errors[role]=roles[role]+nameHelp
   if(!/^[a-f0-9]{12}$/i.test($(role+'Pin').value.trim()))errors[role+'Pin']='请填写'+roles[role]+'在「接收授权」生成的 12 位接收码。'
  }
 }
 if(op==='pick')picks.forEach((v,k)=>{if(!v)errors['pick'+k]=products[k]+'请从本版 '+current.items.filter((r,i)=>i%3===k).map(r=>short(r.code)).join('、')+' 中选一件。'})
 const msg=noteError($('note')?.value||'',op==='change'||op==='return')
 if(msg&&op!=='check')errors.note=msg
 if(op==='approve'&&!$('confirmList').checked)errors.confirmList='请先核对入选编号、裁口和安全区，再勾选确认。'
 return errors
}
$('credentials').oninput=e=>{
 const id=e.target.id
 if($(id)?.hasAttribute('aria-invalid'))fieldError(id,authErrors()[id])
 txt('loginError','')
}
function locateErrors(){
 const errors={}
 for(const id of ['mx','my']){
  const el=$(id),v=el.valueAsNumber
  if(!Number.isInteger(v)||v<0||v>+el.max)errors[id]=proofItem.product+(id==='mx'?'横向 X':'纵向 Y')+' 请填 0–'+el.max+' mm 的整数。'
 }
 return errors
}
let attached=null
function markText(m){
 return short(m.code)+' '+products[Number(m.code.at(-1))-1]+' · X '+m.x+' / Y '+m.y+' mm'
}
function markLink(m,id){
 return m?'<button class="alt marker" onclick="openMark(\''+id+'\',\''+m.code+'\','+m.x+','+m.y+')">查看定位　'+markText(m)+'</button>':''
}
function openMark(id,code,x,y){
 if(current.id!==id)jump(id)
 inspect(current.items.findIndex(r=>r.code===code),{code,x,y})
}
function position(){
 return {code:proofItem.code,x:+$('mx').value,y:+$('my').value}
}
function locate(){
 $('windowMM')?.remove()
 put('detail','')
 if(report(locateErrors(),$('locator')))return
 const m=position(),[w,h,b]=proofItem.spec
 const left=Math.max(0,Math.min(w-8,m.x-4)),top=Math.max(0,Math.min(h-8,m.y-4))
 const offset=$('ruler').hidden?b:0
 const rect=document.createElement('i');rect.id='windowMM'
 rect.style.cssText='left:'+100*(left+offset)/(w+2*offset)+'%;top:'+100*(top+offset)/(h+2*offset)+'%;width:'+800/(w+2*offset)+'%;height:'+800/(h+2*offset)+'%'
 $('drawing').firstElementChild.append(rect)
 if(!offset)rect.scrollIntoView({block:'nearest',inline:'nearest'})
 const src='/detail?'+new URLSearchParams({...m,id:current.id})
 put('detail','<img alt="原稿局部" width="92"><div><b>'+markText(m)+'</b><br>原稿局部 · AI生成<br>选区 '+left+'–'+(left+8)+' × '+top+'–'+(top+8)+' mm</div>')
 const image=$('detail').querySelector('img')
 image.onerror=()=>{if(image.isConnected)txt('detail','无法读取局部，请检查原稿或连接，点「查看局部」重试。')}
 image.src=src
}
function bindDrawing(){
 const area=$('drawing').firstElementChild
 if($('locator').hidden)return
 area.classList.add('target')
 area.onclick=e=>{
  const [w,h,b]=proofItem.spec,offset=$('ruler').hidden?b:0
  const box=area.getBoundingClientRect()
  $('mx').value=Math.round((e.clientX-box.left)/box.width*(w+2*offset)-offset)
  $('my').value=Math.round((e.clientY-box.top)/box.height*(h+2*offset)-offset)
  locate()
 }
 if($('detail').firstChild)locate()
}
$('locate').onclick=locate
$('locator').oninput=e=>{
 $('windowMM')?.remove();put('detail','')
 fieldError(e.target.id,locateErrors()[e.target.id])
}
$('attach').onclick=()=>{
 if(report(locateErrors(),$('locator')))return
 attached=position();dirty=true
 put('marked',markLink(attached,current.id)+' <button class="alt" onclick="attached=null;put(\'marked\',\'\')">移除</button>')
 $('proof').close();$('note').focus();$('note').scrollIntoView({block:'center'})
}
