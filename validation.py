"""Field errors shared by account, production and handoff endpoints."""
import re
from core import require, FieldErrors

products=['明信片','帆布袋印区','冰箱贴']
fields=['净宽','净高','单侧出血','安全内缩']

def string(x):
    return x.strip() if isinstance(x,str) else ''

def validate(errors):
    if errors:raise FieldErrors(errors)

def check_name(raw):
    name=string(raw).lower()
    return name if re.fullmatch('[a-z][a-z0-9_-]{2,19}',name) and not re.search('[0-9]{7}',name) else ''

def check_note(a,errors,required=False,key='note'):
    msg=string(a.get('note'))
    if required and not msg:
        errors[key]='请说明改动或需要修改的产品、位置及要求。'
    elif len(msg)>180 or re.search(r'\d{7}|@|\x00',msg):
        errors[key]='请填写 180 字以内的制稿要求，去掉联系方式和连续七位数字。'
    return msg

def design(a,tones):
    errors={}
    theme=string(a.get('theme'))
    if not re.fullmatch(r'[a-zA-Z0-9一-龥 ·]{1,12}',theme) or re.search(r'\d{7}',theme) or not re.search('[a-zA-Z0-9一-龥]',theme):
        errors['theme']='主题需 1–12 字，含汉字、英文或数字，可加空格或间隔号，避免连续七位数字。'
    tone=a.get('tone',0)
    if type(tone)!=int or not 0<=tone<len(tones):errors['tone']='请选择列表中的配色。'
    if a.get('parent'):check_note(a,errors,True,'revisionNote')
    raw=a.get('specs')
    require(type(raw)==list and len(raw)==3,'请提供明信片、帆布袋印区、冰箱贴三件规格。')
    specs=[]
    for i,row in enumerate(raw):
        prefix=products[i]
        require(type(row)==list and len(row)==4,prefix+'请填写净宽、净高、单侧出血和安全内缩。')
        values=[int(z) if re.fullmatch('[0-9]{1,3}',str(z)) else 0 for z in row]
        specs.append(values)
        w,h,b,s=values
        valid=40<=w<=300 and 40<=h<=300
        for k,(low,high) in enumerate([(40,300),(40,300),(1,6),(2,min(w,h)*12//100 if valid else 36)]):
            if not low<=values[k]<=high:
                errors[f's{i}{k}']=f'{prefix}{fields[k]}请填 {low}–{high} mm 的整数。'
        if valid and not 65*h<=100*w<=180*h:
            errors[f's{i}0']=f'{prefix}宽高比须为 0.65–1.8，按当前净高请将净宽改为 {max(40,(65*h+99)//100)}–{min(300,180*h//100)} mm。'
    validate(errors)
    return theme,specs,tone

def region(a,doc):
    mark=a.get('mark')
    if mark is None:return
    require(type(mark)==dict,'请重新选择校样位置。')
    item=next((r for r in doc['items'] if r['code']==mark.get('code')),None)
    require(item,'标注不属于本版，请在本版重新定位。')
    w,h,b,s=item['spec']
    x,y=mark.get('x'),mark.get('y')
    require(type(x)==type(y)==int and 0<=x<=w and 0<=y<=h,
            f"{item['product']}净裁区横向 0–{w}，纵向 0–{h} mm，请重新定位。")
    return dict(code=item['code'],x=x,y=y)
