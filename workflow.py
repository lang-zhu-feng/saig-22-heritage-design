"""Local work orders. Each edition is bound to an immutable jobs row."""
from core import *
from validation import *

init("""
create table if not exists jobs(id text primary key,sid text,body text);
create index if not exists job_owner on jobs(sid);
create table if not exists accounts(
 name text primary key,role text not null,salt text not null,pw text not null);
create table if not exists logins(sid text primary key,name text,expires integer);
create table if not exists editions(
 id text primary key, series text not null, rev integer not null, designer text,
 buyer text, printer text, status text, picks text, report text, unique(series,rev));
create table if not exists events(
 seq integer primary key, id text, actor text, action text, note text, stamp text, picks text);
create table if not exists inbox(
 seq integer, name text, seen integer default 0, primary key(seq,name));
create table if not exists requests(
 owner text, token text, id text, fingerprint text, primary key(owner,token))
;create table if not exists invitations(name text primary key, secret text, expires integer);
create table if not exists marks(seq integer primary key, body text not null)
""",3)

tones=['随主题','松石绿','江水蓝','陶砖红']
roles=['designer','buyer','printer']
def now():return datetime.now().isoformat(timespec='seconds')

def account(c,sid):
    row=c.execute('select a.name,role from accounts a join logins l using(name) where sid=? and expires>?',(sid,time.time())).fetchone()
    return dict(row) if row else dict(name='',role='guest')

def auth(path,a,sid):
    if path=='/logout':
        with db(True) as c:c.execute('delete from logins where sid=?',(sid,))
        return {}
    errors={}
    name=check_name(a.get('name'))
    password=a.get('password')
    if not name:errors['alias']='代号用英文字母开头，3–20 位，可含短数字、下划线、短横线，避免连续七位数字。'
    if not isinstance(password,str) or not 8<=len(password.strip())<=96 or len(password)>96:
        errors['password']='请输入 8–96 位独立口令，首尾空格不计入最低长度。'
    if path=='/register' and a.get('role') not in roles:errors['role']='请选择工作身份。'
    validate(errors)
    with db() as c:row=c.execute('select * from accounts where name=?',(name,)).fetchone()
    salt=secrets.token_hex(16) if not row else row['salt']
    pw=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
    with db(True) as c:
        if path=='/register':
            if not c.execute('insert or ignore into accounts values(?,?,?,?)',(name,a['role'],salt,pw)).rowcount:
                raise FieldErrors({'alias':'代号已注册。请切换到登录，或更换代号。'})
        elif not row or not secrets.compare_digest(pw,row['pw']):
            raise FieldErrors({'password':'代号或口令不匹配，请核对代号后重新输入口令。'})
        c.execute('insert or replace into logins values(?,?,?)',(sid,name,int(time.time()+604800)))
    return {}

def invite(c,u):
    require(u['role'] in ('buyer','printer'),'仅顾客或印厂可签发接收码。')
    code=secrets.token_hex(6)
    expires=int(time.time())+900
    c.execute('insert or replace into invitations values(?,?,?)',(u['name'],digest(code.encode()),expires))
    return dict(code=code,expires=expires)

def recipients(c,a):
    errors={}
    names=[]
    for role,title in [('buyer','顾客'),('printer','印厂')]:
        name=check_name(a.get(role))
        names.append(name)
        pin=string(a.get(role+'Pin')).lower()
        row=c.execute('select secret,expires from invitations i join accounts a using(name) where name=? and role=?',(name,role)).fetchone()
        if not name:errors[role]=title+'代号须用英文字母开头，3–20 位，限字母、短数字、下划线和短横线。'
        if not row or row['expires']<=time.time() or not secrets.compare_digest(row['secret'],digest(pin.encode())):
            errors[role+'Pin']=title+'代号、身份或接收码不匹配，或已过期。请对方在「接收授权」重新生成，再核对代号和新码。'
    msg=check_note(a,errors)
    validate(errors)
    c.executemany('delete from invitations where name=?',[(n,) for n in names])
    return *names,msg

def owner(u,sid):return 'account:'+u['name'] if u['name'] else sid

def guard(c,u,sid):
    require(account(c,sid)==u,'登录状态已改变，请刷新')

def edition(c,key):
    r=c.execute('select * from editions where id=?',(key,)).fetchone()
    if not r:return None
    d=dict(r)
    for k in ('picks','report'):d[k]=unpack(d[k])
    return d

def allowed(d,u):
    return d and u['role'] in roles and d[u['role']]==u['name'] and (u['role']!='printer' or d['status'] in ('proof','checked','approved','returned'))

def access(c,key,u,sid):
    r=c.execute('select * from jobs where id=?',(key,)).fetchone()
    d=edition(c,key)
    require(r and (r['sid']==owner(u,sid) or allowed(d,u)),'该版本不可用或尚未送印，请返回工作台并核对账号与通知')
    return unpack(r['body']),d

def emit(c,d,u,action,msg,mark=None):
    seq=c.execute('insert into events(id,actor,action,note,stamp,picks) values(?,?,?,?,?,?)',
        (d['id'],u['name'],action,msg,now(),pack(d['picks']))).lastrowid
    if mark:c.execute('insert into marks values(?,?)',(seq,pack(mark)))
    for role in roles:
        if allowed(d,dict(name=d[role],role=role)) and d[role]!=u['name']:
            c.execute('insert into inbox(seq,name) values(?,?)',(seq,d[role]))

def publish(c,u,key,designer,buyer,printer,msg,parent=None):
    for role,name in zip(roles,[designer,buyer,printer]):
        require(c.execute('select 1 from accounts where role=? and name=?',(role,name)).fetchone(),
                {'designer':'请先登录设计师账号','buyer':'请核对已注册的顾客代号','printer':'请核对已注册的印厂代号'}[role])
    series,rev=(parent['series'],parent['rev']+1) if parent else (key,1)
    c.execute("insert into editions values(?,?,?,?,?,?,'review','[]','[]')",(key,series,rev,designer,buyer,printer))
    emit(c,edition(c,key),u,'改稿送选' if parent else '发起选款',msg)

def latest(c,d):
    require(d and not c.execute('select 1 from editions where series=? and rev>?',(d['series'],d['rev'])).fetchone(),'已有新版本，请刷新并打开最新稿')

def revise(c,key,u,sid):
    old,d=access(c,key,u,sid)
    latest(c,d)
    require(u['role']=='designer' and d['status'] in ('change','returned'),'仅待修改的设计可以改稿')
    return old,d

def state(c,u,sid,light=False):
    inbox=c.execute('select coalesce(max(seq),0),coalesce(sum(1-seen),0) from inbox where name=?',(u['name'],)).fetchone()
    latest_id=c.execute('select coalesce(max(rowid),0) from jobs where sid=?',(owner(u,sid),)).fetchone()[0]
    stamp=[u['name'],*inbox,latest_id,c.execute('select coalesce(max(seq),0) from events where actor=?',(u['name'],)).fetchone()[0]]
    out=dict(user=u,stamp=stamp,unread=inbox[1])
    if light:return out
    out['jobs']=[]
    rows=c.execute("""select j.id,j.body from jobs j left join editions e on j.id=e.id
      where sid=? or e.buyer=? or (e.printer=? and e.status in ('proof','checked','approved','returned'))
      order by j.rowid desc""",(owner(u,sid),u['name'],u['name']))
    for row in rows:
        job=unpack(row['body'])
        d=edition(c,row['id'])
        if d:
            d['events']=[dict(r) for r in c.execute("""select e.*, i.seen, m.body as mark from events e left join marks m on e.seq=m.seq left join inbox i
              on e.seq=i.seq and i.name=? where e.id=? order by e.seq""",(u['name'],row['id']))]
            for ev in d['events']:
                ev['picks']=unpack(ev['picks'])
                if ev['mark']:ev['mark']=unpack(ev['mark'])
            job['flow']=d
        out['jobs'].append(job)
    return out

