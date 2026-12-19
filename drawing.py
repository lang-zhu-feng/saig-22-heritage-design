# 原创几何源稿。与配方.json 放在同一目录可重新出图。
import math, random, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

def pack(x):return json.dumps(x,ensure_ascii=False)

palettes=[None,['#176557','#fcf0ce','#123638','#e99744'],['#33478d','#faf2d6','#182447','#f48050'],['#913627','#f8e7c3','#233d44','#eab455']]
names=['拱下日影','满铺砖花','巷口路牌']
def render(theme,j,spec,code,tone=0):
    w,h,b,s=spec
    px=lambda v:math.ceil(v*300/25.4)
    W,H=map(px,[w+2*b,h+2*b])
    L=px(b+s)+max(5,px(min(w,h)*.008))
    A,B=W-2*L,H-2*L
    m=min(A,B)
    rng=random.Random(theme+str(j))
    brick='巴公' in theme
    palette=['#913627','#f8e7c3','#233d44','#eab455'] if brick else rng.choice([['#225f57','#f6e5be','#132e39','#f38154'],['#303970','#f8f0d5','#212544','#e4a251'],['#97432f','#f5e8ce','#45262d','#f9bc60']])
    if tone:palette=palettes[tone]
    red,paper,ink,gold=palette
    bg=[paper,red,ink][j]
    im=Image.new('RGB',(W,H),bg)
    d=ImageDraw.Draw(im)
    boxes=[]
    def text(title,x,y,height,color,limit=A*.96,bold=True,anchor='mm'):
        size=round(height)
        while True:
            font=ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size)
            if font.getlength(title)<limit:break
            size=int(size*.92)
        # Keep actual ink inside the safe zone even for narrow, long mixed-script titles.
        l,t,r,bottom=d.textbbox((x,y),title,font=font,anchor=anchor)
        x+=max(0,L-l)-max(0,r-(W-L))
        y+=max(0,L-t)-max(0,bottom-(H-L))
        bounds=[int(v) for v in d.textbbox((x,y),title,font=font,anchor=anchor)]
        if min(bounds[0],bounds[1],W-bounds[2],H-bounds[3])<px(b+s):
            raise ValueError('文字超出安全区，请缩短主题或放大净尺寸')
        if title=='AI生成' and bounds[3]-bounds[1]<min(W,H)*.05:
            raise ValueError('标识过小，请调整净尺寸或安全边')
        boxes.append(bounds)
        d.text((x,y),title,font=font,fill=color,anchor=anchor)
    def sun(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    def box(x,y,w,h,c):d.rectangle((x,y,x+w,y+h),fill=c)
    def arch(x,y,r,h,color):
        d.pieslice((x-r,y-r,x+r,y+r),180,360,fill=color)
        box(x-r,y,2*r,h,color)
    if j==0:
        sun(W*.71,H*.315,m*.25,gold)
        baseline=L+B*.59
        count=rng.choice([3,4,5]) if not brick else 3
        step=W/(count+.5)
        for i in range(count):
            x=step*(i+.75)
            y=baseline-B*rng.uniform(.09,.22)
            for factor,col in [(1,red),(.79,paper),(.71,red),(.52,ink)]:
                arch(x,y,step*.46*factor,baseline-y,col)
            if i==count-1:sun(x,baseline-B*.06,min(step*.145,B*.05),gold)
        box(0,baseline,W,B*.023,ink)
        text(theme,L,L+.725*B,B*.13,ink,A*.95,anchor='lm')
        text('JIANG’AN   /   01',L,L+.925*B,m*.047,red,A*.43,anchor='lm')
        mark=ink
    if j==1:
        step=W/rng.choice([5,6,7])
        for r in range(int(H/step)+2):
            for i in range(-1,math.ceil(W/step)+1):
                x,y=step*(i+(r%2)*.5),r*step
                R=step*.44
                clr=paper if (r+i)%3 else gold
                d.polygon([(x-R,y),(x,y-R),(x+R,y),(x,y+R)],fill=clr)
                sun(x,y,R*.59,red)
                for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:sun(x+R*.29*dx,y+R*.29*dy,R*.15,clr)
        box(0,H*.36,W,H*.28,paper)
        text(theme,W*.5,H*.495,min(H*.16,B*.23),red)
        box(0,L+B*.829,W,H,red)
        text('JIANG’AN   /   02',L,L+B*.92,m*.046,paper,A*.43,anchor='lm')
        mark=paper
    if j==2:
        for r in range(7):
            dx=W*(r*.055+.51)
            d.line((dx,0,dx+H*.28,H*.42),gold,width=max(2,int(m*.01)))
        text('江 岸   /   03',L,L+B*.095,m*.063,paper,A*.5,anchor='lm')
        d.rounded_rectangle((L,L+B*.22,W-L,L+B*.69),radius=m*.065,fill=paper)
        text(theme,W/2,L+B*.45,B*.23,ink,A*.88)
        step=A/rng.choice([12,16,20])
        for i in range(int(A/step)):box(L+i*step,L+B*.75,step*.67,B*.035,gold if i%2 else red)
        text('OLD TOWN',L,L+B*.925,m*.047,paper,A*.43,anchor='lm')
        mark=paper
    text('AI生成',W-L,H-L,math.ceil(min(W,H)*.081),mark,A*.54,anchor='rb')
    info=PngImagePlugin.PngInfo()
    info.add_itxt('AIGC',pack({'AIGC':dict(Label='1',ContentProducer='JiangAnStudio22',ProduceID=code,ReservedCode1='',ContentPropagator='JiangAnStudio22',PropagateID=code,ReservedCode2='')}))
    info.add_text('TextBoxesPX',pack(boxes))
    info.add_itxt('Title',theme+' · '+names[j])
    info.add_text('TrimBleedSafeMM',','.join(map(str,spec)))
    return im,info

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    doc=json.loads((root/'配方.json').read_text(encoding='utf8'))
    output=root/'再制'
    output.mkdir(exist_ok=True)
    for i,r in enumerate(doc['items']):
        im,info=render(doc['theme'],i//3,doc['specs'][i%3],r['code'],doc['tone'])
        im.save(output/(r['code']+'.png'),dpi=(300,300),pnginfo=info)
