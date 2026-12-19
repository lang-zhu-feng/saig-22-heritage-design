import os,sys,sqlite3,json,io,csv,time,secrets,threading,hashlib,re,base64,traceback
from pathlib import Path
from datetime import datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs,quote
from http.cookies import SimpleCookie
from contextlib import contextmanager
os.chdir(Path(__file__).parent)
sys.path.insert(0,str(Path('vendor').absolute()))
ROOT=Path(os.getenv('APP_DATA','data'))
ROOT.mkdir(exist_ok=True,parents=True)
PORT=int(os.getenv('APP_PORT','8622'))
BASE='http://127.0.0.1:'+str(PORT)
COOKIE='local22' if PORT==8622 else 'local22_'+str(PORT)
class InputError(ValueError):pass
class FieldErrors(InputError):
    def __init__(self,fields):
        self.fields=fields
        super().__init__(next(iter(fields.values())))
def require(x,m='输入不符合要求，请检查后重试'):
    if not x: raise InputError(m)
def clean(x,n=40):
    require(isinstance(x,str) and 0<len(x.strip())<=n and '\0' not in x,'请填写完整信息并检查长度')
    return x.strip()
def uid(): return secrets.token_hex(8)
def digest(b):return hashlib.sha256(b).hexdigest()
def unpack(x): return json.loads(x)
def pack(x): return json.dumps(x,ensure_ascii=False)
def csvdata(rows):
    buf=io.StringIO(newline='')
    for row in rows:csv.writer(buf).writerow([("'" if re.match(r'^[\s]*[=\-+@]',str(v)) else '')+str(v) for v in row])
    return buf.getvalue().encode('utf-8-sig')
def file(b,t='image/png',n=''):return b,t,n
@contextmanager
def db(write=False):
    c=sqlite3.connect(ROOT/'store.db',timeout=20)
    c.row_factory=sqlite3.Row
    try:
        if write:c.execute('begin immediate')
        yield c
        c.commit()
    finally:c.close()
def init(sql,version=1):
    with db() as c:c.executescript(sql+f';pragma user_version={version};')
def serve(api):
    class Request(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):self.handle_api(False)
        def do_POST(self):self.handle_api(True)
        def handle_api(self,post):
            try:
                require(self.headers.get('Host') in (BASE[7:],'localhost:'+str(PORT)),'仅限本机访问')
                route=urlparse(self.path)
                cookies=SimpleCookie(self.headers.get('Cookie',''))
                sid=cookies[COOKIE].value if COOKIE in cookies else ''
                new=not re.fullmatch('[a-f0-9]{48}',sid)
                if new:sid=secrets.token_hex(24)
                if route.path=='/favicon.ico':result=file(b'','image/x-icon')
                elif route.path=='/':
                    result=file(Path('studio.html').read_bytes(),'text/html; charset=utf-8')
                elif route.path in ('/style.css','/ui.js','/studio.css','/studio.js','/forms.js'):
                    result=file(Path(route.path[1:]).read_bytes(),'text/css' if route.path.endswith('css') else 'text/javascript; charset=utf-8')
                else:
                    if post:
                        require(self.headers.get('Origin') in (None,BASE,'http://localhost:'+str(PORT)) and self.headers.get('X-App')=='22' and not new,'请在本机刷新页面后重试')
                        n=int(self.headers.get('Content-Length','0'))
                        require(0<n<=16000000,'请求过大或内容为空')
                        args=unpack(self.rfile.read(n))
                        require(type(args)==dict)
                    else:args={k:v[0] for k,v in parse_qs(route.query).items()}
                    result=api(route.path,args,digest(sid.encode()),post)
                if not isinstance(result,tuple):result=file(pack(result).encode(),'application/json; charset=utf-8')
                status=200
            except Exception as e:
                if not isinstance(e,(KeyError,ValueError,TypeError,FileNotFoundError)):traceback.print_exc()
                message=str(e) if isinstance(e,InputError) else '暂时无法处理，请检查服务和文件是否完整，再重试。'
                result=file(pack(dict(error=message,fields=getattr(e,'fields',{}))).encode(),'application/json; charset=utf-8')
                if not post and self.headers.get('Sec-Fetch-Mode')=='navigate' and self.path.startswith('/file?'):
                    from html import escape
                    page=('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                          '<title>文件暂不可用 · 江岸印作</title><link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/studio.css">'
                          '<main><section><h1>文件暂不可用</h1><p>'+escape(message)+'</p><p>登录接收账号，从工作通知打开对应版本。印厂确认后再下载打样包。</p>'
                          '<a class="btn" href="/">返回我的工作台</a></section></main></html>')
                    result=file(page.encode(),'text/html; charset=utf-8')
                status=400
                new=False
            b,t,n=result
            self.send_response(status)
            if new or post and status==200 and route.path in ('/login','/register'):self.send_header('Set-Cookie',COOKIE+'='+sid+'; Path=/; HttpOnly; SameSite=Strict; Max-Age=604800')
            if n:self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(n))
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Length',str(len(b)))
            self.send_header('Content-Type',t)
            self.end_headers()
            try:self.wfile.write(b)
            except OSError:pass
    srv=ThreadingHTTPServer(('127.0.0.1',PORT),Request)
    print(BASE,flush=True)
    if '--open' in sys.argv:
        import webbrowser
        webbrowser.open(BASE)
    srv.serve_forever()

