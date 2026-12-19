from core import *
import zipfile,math,shutil
from PIL import Image
from workflow import *
from validation import design,products,region,check_note,validate
from drawing import render,names
motifs=['弧券、圆日与投影','菱形砖饰和四瓣花','街牌、平行线与路标']
rights='本项目自绘几何路径，无外部照片或肖像；本机微软雅黑仅作栅格排字，未附字体文件，商用授权待核'
header=['编号','主题','构图','产品','净尺寸mm','单侧出血mm','安全内缩mm','像素','制作人','来源位置','使用依据','日期','AI参与','显式','隐式','元素','配色','含出血mm','安全区mm','文件名','SHA256']

def dimensions(spec):
    w,h,b,s=spec
    return [math.ceil((v+2*b)*300/25.4) for v in (w,h)]

def source_rows(doc):
    rows=[header]
    for i,r in enumerate(doc['items']):
        w,h,b,s=r['spec']
        rows.append([r['code'],doc['theme'],r['style'],r['product'],f'{w}×{h}',b,s,'×'.join(map(str,r['size'])),
            '江岸印作本地工具',r['source'],rights,doc['date'],'AI辅助编写原创构图，未接外部生图','右下 AI生成','PNG iTXt AIGC',
            motifs[i//3],tones[doc['tone']],f'{w+2*b}×{h+2*b}',f'{w-2*s}×{h-2*s}',r['code']+'.png',r['sha256']])
    return rows

def job(a,u,sid):
    require(u['role'] in ('designer','guest'),'仅设计师或本机私稿可制稿')
    theme,specs,tone=design(a,tones)
    key=uid()
    who=owner(u,sid)
    token=clean(a.get('token',uid()),64)
    fingerprint=digest(pack([theme,specs,tone,a.get('parent'),a.get('note')]).encode())
    def retry(c):
        row=c.execute('select * from requests where owner=? and token=?',(who,token)).fetchone()
        if row:
            require(row['fingerprint']==fingerprint,'参数已改变，请重新提交')
            return access(c,row['id'],u,sid)[0]
    with db() as c:
        prior=retry(c)
        if prior:return prior
        if a.get('parent'):
            old,d=revise(c,a['parent'],u,sid)
            msg=string(a['note'])
            require((theme,specs,tone)!=(old['theme'],old['specs'],old['tone']),'请实际修改主题、配色或尺寸，再送顾客复选')
    doc=dict(theme=theme,id=key,date=now(),specs=specs,tone=tone,items=[],rights=rights)
    folder=ROOT/key
    folder.mkdir()
    try:
        for j,name in enumerate(names):
            for k,product in enumerate(products):
                code=key+'-'+str(j+1)+str(k+1)
                im,info=render(theme,j,specs[k],code,tone)
                f=folder/(code+'.png')
                im.save(f,dpi=(300,300),pnginfo=info)
                size=im.size
                pixels=digest(im.tobytes())
                im.thumbnail((720,720))
                view=folder/(code+'-view.png')
                im.save(view,pnginfo=info)
                source='图案源稿.py / render · 构图'+str(j+1)
                doc['items'].append(dict(code=code,product=product,style=name,size=size,spec=specs[k],source=source,
                    motif=motifs[j],pixels=pixels,sha256=digest(f.read_bytes()),preview=digest(view.read_bytes())))
        if a.get('parent') and old['specs']==specs:
            require(any(r['pixels']!=o.get('pixels') for r,o in zip(doc['items'],old['items'])),'图案画面没有改变，请选用其他配色或主题')
        (folder/'来源表.csv').write_bytes(csvdata(source_rows(doc)))
        (folder/'配方.json').write_text(pack(doc),encoding='utf8')
        (folder/'图案源稿.py').write_bytes(Path('drawing.py').read_bytes())
        with zipfile.ZipFile(folder/'all.zip','w',zipfile.ZIP_DEFLATED) as z:
            for f in folder.iterdir():
                if f.suffix!='.zip' and not f.name.endswith('-view.png'):z.write(f,f.name)
        with db(True) as c:
            guard(c,u,sid)
            prior=retry(c)
            if prior:
                shutil.rmtree(folder)
                return prior
            c.execute('insert into jobs values(?,?,?)',(key,who,pack(doc)))
            c.execute('insert into requests values(?,?,?,?)',(who,token,key,fingerprint))
            if a.get('parent'):
                old,d=revise(c,a['parent'],u,sid)
                publish(c,u,key,u['name'],d['buyer'],d['printer'],msg,d)
    except Exception:
        shutil.rmtree(folder,ignore_errors=True)
        raise
    return doc

def preflight(doc):
    """Read all nine originals and their source records from disk, never the thumbnails."""
    folder=ROOT/doc['id']
    results=[]
    target='来源表或配方'
    try:
        require((folder/'来源表.csv').read_bytes()==csvdata(source_rows(doc)),'来源表与批次不符，请恢复备份或退回重制')
        require(unpack((folder/'配方.json').read_bytes())==doc,'配方与版本不一致，请退回重制')
        require(len(doc['items'])==9)
        for i,r in enumerate(doc['items']):
            code=r['code']
            target=r['product']+' '+code[-2:]
            spec=doc['specs'][i%3]
            data=(folder/(code+'.png')).read_bytes()
            require(digest(data)==r['sha256'],target+' 原稿摘要不符，请恢复或退回')
            require(digest((folder/(code+'-view.png')).read_bytes())==r['preview'],code+' 预览不符，请退回重制')
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                label=unpack(im.info.get('AIGC','{}')).get('AIGC',{})
                require(im.format=='PNG' and im.mode=='RGB' and label.get('ProduceID')==code and label.get('Label')=='1',code+' 格式或 AI 声明缺失')
                require(im.info.get('TrimBleedSafeMM')==','.join(map(str,spec)) and list(im.size)==dimensions(spec)==r['size']
                        and r['spec']==spec and all(abs(v-300)<.01 for v in im.info.get('dpi',(0,0))),code+' 像素、规格或 DPI 不符')
                boxes=unpack(im.info.get('TextBoxesPX','[]'))
                inset=math.ceil(sum(spec[2:])*300/25.4)
                require(len(boxes)>=3 and all(min(l,t,im.width-rx,im.height-by)>=inset for l,t,rx,by in boxes)
                        and boxes[-1][3]-boxes[-1][1]>=min(im.size)*.05,code+' 文字或 AI 标识越过安全边')
                require(digest(im.tobytes())==r['pixels'],code+' 原稿像素不一致')
                mm=[round(x/dpi*25.4,3) for x,dpi in zip(im.size,im.info['dpi'])]
                results.append(dict(code=code,px=list(im.size),mm=mm,sha256=digest(data),spec=spec,textSafe=True))
    except OSError:raise InputError(target+' 文件缺失或无法读取，请恢复备份后重试，或退回设计师重制')
    return results


def action(a,u,sid):
    op=a.get('op')
    key=a['id']
    with db(True) as c:
        guard(c,u,sid)
        doc,d=access(c,key,u,sid)
        role=u['role']
        if op=='send':
            require(role=='designer' and not d and 'tone' in doc,'请用设计师账号生成新稿，已送选的版本不能重复发送')
            publish(c,u,key,u['name'],*recipients(c,a))
            return {}
        latest(c,d)
        errors={}
        msg=check_note(a,errors,op in ('change','return'))
        mark=region(a,doc) if op in ('change','return','pick') else None
        if op in ('change','pick'):
            require(role=='buyer' and d['status']=='review','仅指定顾客能处理待选版')
            picks=a.get('picks',[])
            require(type(picks)==list and len(picks)==3,'请为明信片、帆布袋印区和冰箱贴各选一款。')
            for i,v in enumerate(picks):
                if v not in [r['code'] for r in doc['items'][i::3]] and not (v=='' and op=='change'):
                    errors['pick'+str(i)]=products[i]+'请从本版 '+ '、'.join(r['code'][-2:] for r in doc['items'][i::3])+' 中选一件。'
            validate(errors)
            d['picks']=picks
            status,title=('change','顾客要求修改') if op=='change' else ('proof','选款送印')

        elif op in ('return','check','approve'):
            require(role=='printer' and d['status'] in ('proof','checked'),'仅指定印厂能处理待校版')
            if op=='return':
                validate(errors)
                status,title='returned','印厂退回'
            elif op=='check':
                d['report']=preflight(doc)
                status,title,msg='checked','九件文件复核通过','原稿、规格、来源与 SHA256 一致'
            else:
                require(d['status']=='checked' and d['report'] and a.get('confirmed')==d['picks'],'请先复核九件文件，再核对三件选款编号')
                require(preflight(doc)==d['report'],'复核结果有变化，请重新检查')
                validate(errors)
                status,title='approved','印厂确认校样'
        else:raise InputError('未知操作')
        d['status']=status
        c.execute('update editions set status=?,picks=?,report=? where id=?',(status,pack(d['picks']),pack(d['report']),key))
        emit(c,d,u,title,msg,mark)
    return {}

def approved_zip(doc,d):
    require(d and d['status']=='approved','本版尚未通过印厂校样')
    require(preflight(doc)==d['report'],'文件已变化，请暂停打样')
    buf=io.BytesIO()
    folder=ROOT/doc['id']
    rows=source_rows(doc)
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as archive:
        selected=[rows[0]]
        for code in d['picks']:
            row=next(r for r in rows[1:] if r[0]==code)
            data=(folder/(code+'.png')).read_bytes()
            require(digest(data)==row[-1],'原稿发生变化，暂停交接')
            archive.writestr(code+'.png',data)
            selected.append(row)
        archive.writestr('来源表.csv',csvdata(selected))
        archive.writestr('校样单.json',pack(dict(id=doc['id'],theme=doc['theme'],series=d['series'],rev=d['rev'],
            selected=d['picks'],inspection=d['report'],confirmed=d['confirmed'],printer=d['printer'],
            instruction='仅打样 selected 三件，含出血，RGB 300 DPI 按 100% 输出。字号、刀模、颜色与材质须现场确认。')))
    return file(buf.getvalue(),'application/zip',f"打样-V{d['rev']}-{doc['id']}.zip")

def fetch_file(doc,d,u,f):
    folder=ROOT/doc['id']
    private=u['role'] in ('designer','guest')
    if f=='proof.zip':
        require(d and d['status']=='approved','本版尚未通过印厂校样')
        with db() as c:
            d['confirmed']=c.execute("select stamp from events where id=? order by seq desc limit 1",(doc['id'],)).fetchone()[0]
        return approved_zip(doc,d)
    if f=='来源表.csv':
        data=(folder/f).read_bytes()
        if 'tone' in doc:require(data==csvdata(source_rows(doc)),'来源表不一致，请暂停交接')
        return file(data,'text/csv; charset=utf-8',doc['id']+'-'+f)
    if f=='all.zip':
        require(private,'仅设计师可以下载九件设计档')
        data=(folder/f).read_bytes()
        if 'tone' in doc:
            preflight(doc)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                require(set(z.namelist())=={r['code']+'.png' for r in doc['items']}|{'配方.json','来源表.csv','图案源稿.py'} and
                        all(z.read(n)==(folder/n).read_bytes() for n in z.namelist()),'设计包与文件不一致，请重新制稿')
        return file(data,'application/zip',doc['id']+'-九件设计档.zip')
    for r in doc['items']:
        if f==r['code']+'-view.png':
            data=(folder/f).read_bytes()
            require(not r.get('preview') or digest(data)==r['preview'],'预览有变化，请退回')
            return file(data)
        if f==r['code']+'.png':
            require(private or d and d['status']=='approved' and r['code'] in d['picks'],'只开放印厂确认后的入选原稿')
            data=(folder/f).read_bytes()
            require(not r.get('sha256') or digest(data)==r['sha256'],'原稿已变化，请重新校样')
            return file(data,n=f)
    raise InputError('文件不属于本版')

def api(path,a,sid,post):
    if path=='/version':return dict(build='22.09',instance=digest(str(ROOT.resolve()).encode())[:20])
    if post and path in ('/register','/login','/logout'):return auth(path,a,sid)
    with db() as c:
        c.execute('begin')
        u=account(c,sid)
        if path in ('/state','/pulse','/list'):
            result=state(c,u,sid,path=='/pulse')
            return result['jobs'] if path=='/list' else result
        if path in ('/file','/detail'):doc,d=access(c,a.get('id'),u,sid)
    if path=='/detail':
        # Inspect an 8 mm window from decoded artwork without releasing the full file.
        mark=region({'mark':dict(code=a.get('code'),x=int(a.get('x')),y=int(a.get('y')))},doc)
        item=next(r for r in doc['items'] if r['code']==mark['code'])
        data=(ROOT/doc['id']/(item['code']+'.png')).read_bytes()
        require(digest(data)==item.get('sha256'),'无法核对原稿，请退回或恢复文件。')
        w,h,b,_=item['spec']
        with Image.open(io.BytesIO(data)) as im:
            bounds=[]
            for v,length,pixels in [(mark['x'],w,im.width),(mark['y'],h,im.height)]:
                start=max(0,min(v-4,length-8))
                bounds.append([round((start+b+offset)*pixels/(length+2*b)) for offset in (0,8)])
            buf=io.BytesIO()
            from PIL.PngImagePlugin import PngInfo
            meta=PngInfo()
            meta.add_itxt('AIGC',im.info['AIGC'])
            from PIL import ImageDraw,ImageFont
            crop=im.crop((bounds[0][0],bounds[1][0],bounds[0][1],bounds[1][1]))
            view=Image.new('RGB',(crop.width,crop.height+18),'#203e3b')
            view.paste(crop)
            ImageDraw.Draw(view).text((4,crop.height+1),'局部 · AI生成',font=ImageFont.truetype('msyh.ttc',11),fill='white')
            view.save(buf,format='PNG',pnginfo=meta)
            return file(buf.getvalue())
    if path=='/file':return fetch_file(doc,d,u,a['f'])
    require(post)
    require(a.get('identity',u['name'])==u['name'],'当前账号已改变，请刷新再操作')
    if path=='/invite':
        with db(True) as c:
            guard(c,u,sid)
            return invite(c,u)
    if path=='/new':return job(a,u,sid)
    if path=='/act':return action(a,u,sid)
    if path=='/read':
        with db(True) as c:
            guard(c,u,sid)
            c.execute('update inbox set seen=1 where name=? and seq<=?',(u['name'],int(a['through'])))
        return {}
    raise InputError('未找到操作')

if __name__=='__main__':serve(api)

