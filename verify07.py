"""Read exported files independently and compare decoded originals to the drawing source."""
import sys, json, zipfile, csv, io, hashlib, math
from pathlib import Path
from PIL import Image, ImageChops
from verify import verify
from drawing import render

def boundaries():
    tests=[]
    for spec in [[40,40,6,4],[40,61,6,4],[72,40,6,4],[300,300,1,36]]:
        for style in range(3):
            im,meta=render('汉口江滩街巷风光纪念系列',style,spec,'boundary')
            buf=io.BytesIO()
            im.save(buf,format='PNG',pnginfo=meta)
            boxes=json.loads(Image.open(buf).info['TextBoxesPX'])
            inset=math.ceil(sum(spec[2:])*300/25.4)
            margin=min(min(l,t,im.width-r,im.height-b) for l,t,r,b in boxes)-inset
            mark=round((boxes[-1][3]-boxes[-1][1])/min(im.size),4)
            assert margin>=0 and mark>=.05
            for i,(l,t,r,b) in enumerate(boxes):
                for x,y,z,w in boxes[i+1:]:
                    assert r<=x or z<=l or b<=y or w<=t
            tests.append(dict(spec=spec,style=style+1,extraPixels=margin,labelRatio=mark))
    return tests

def audit(design,proof):
    with zipfile.ZipFile(design) as z,zipfile.ZipFile(proof) as p:
        doc=json.loads(z.read('配方.json'))
        assert doc['specs']==[[148,100,3,4],[220,260,3,4],[80,60,2,4]]
        report=verify(design,doc['specs'])
        assert len(z.namelist())==12 and not any('-view' in n for n in z.namelist())
        assert len({r['code'] for r in doc['items']})==9
        slip=json.loads(p.read('校样单.json'))
        chosen=[doc['id']+'-'+code for code in ['11','22','33']]
        assert slip['id']==doc['id'] and slip['selected']==chosen and slip['rev']==3
        assert sorted(p.namelist())==sorted([x+'.png' for x in chosen]+['来源表.csv','校样单.json'])
        read=lambda archive:list(csv.DictReader(io.StringIO(archive.read('来源表.csv').decode('utf-8-sig'))))
        rows=read(z)
        assert read(p)==[row for row in rows if row['编号'] in chosen]
        assert z.read('图案源稿.py')==Path('drawing.py').read_bytes()
        for i,r in enumerate(doc['items']):
            code=r['code']
            name=code+'.png'
            data=z.read(name)
            if code in chosen:assert p.read(name)==data
            row=rows[i]
            w,h,b,s=spec=doc['specs'][i%3]
            expected=[math.ceil((v+2*b)*300/25.4) for v in (w,h)]
            assert row['文件名']==name and row['净尺寸mm']==f'{w}×{h}' and row['安全区mm']==f'{w-2*s}×{h-2*s}'
            assert row['单侧出血mm']==str(b) and row['安全内缩mm']==str(s)
            assert row['元素'] and '商用授权待核' in row['使用依据'] and row['来源位置'] and row['AI参与']
            assert row['SHA256']==r['sha256']==hashlib.sha256(data).hexdigest()
            im=Image.open(io.BytesIO(data))
            assert json.loads(im.info['AIGC'])['AIGC']['ProduceID']==code
            assert slip['inspection'][i]['textSafe']
            assert list(im.size)==expected==slip['inspection'][i]['px']
            assert im.info['TrimBleedSafeMM']==','.join(map(str,spec))
            assert slip['inspection'][i]['sha256']==row['SHA256']
            ref,_=render(doc['theme'],i//3,spec,code,doc['tone'])
            assert ImageChops.difference(im,ref).getbbox() is None
            # CSS guide colors must never be rasterized into a production PNG.
            assert not any(rgb in [(228,39,101),(0,135,127)] for _,rgb in im.getcolors(100000))
            report[i].update(spec=spec,safe=[w-2*s,h-2*s],sha256=row['SHA256'],selected=code in chosen,guidePixels=0)
        return report
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),ensure_ascii=False))

