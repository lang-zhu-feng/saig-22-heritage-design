# 双击启动。只在当前服务和当前目录匹配时复用。
from pathlib import Path
import hashlib,os,sys,webbrowser,http.client,json,runpy
n=22
entry="app.py"
port=int(os.environ.get("APP_PORT",8600+n))


root=Path(__file__).resolve().parent
os.chdir(root)

base='http://127.0.0.1:'+str(port)+'/'
def request(path):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
    try:
        c.request('GET','/'+path)
        r=c.getresponse()
        if r.status!=200:raise ValueError()
        return r.read()
    finally:c.close()
def start():
    headless=bool(os.getenv('SAIG_HEADLESS')) or os.getenv('SAIG_NO_OPEN')=='1'
    try:
        index=request('')
        if index!=(root/'studio.html').read_bytes():raise ValueError()
        version=json.loads(request('version'))
        identity=hashlib.sha256(str(Path(os.getenv('APP_DATA','data')).resolve()).encode()).hexdigest()[:20]
        if version.get('build')!='22.09' or version.get('instance')!=identity:raise ValueError()
    except ConnectionRefusedError:
        sys.path.insert(0,str(root/'vendor'))
        try:
            from PIL import Image,ImageFont
            for font in ['msyh.ttc','msyhbd.ttc']:ImageFont.truetype(font,16)
        except ImportError:sys.exit('缺少 Pillow，请按 README 安装 requirements.txt 后重试。')
        except OSError:sys.exit('缺少微软雅黑常规或粗体，请检查 Windows 中文字体。')
        print(f'正在启动第 {n} 题，服务运行期间请保留此窗口。',flush=True)
        sys.argv=[entry]+([] if headless else ['--open'])
        runpy.run_path(str(root/entry),run_name='__main__')
        return
    except Exception:
        sys.exit(f'端口 {port} 已有其他服务或服务无响应。请检查原窗口后再启动。')
    print(f'第 {n} 题已运行，正在复用 {base}',flush=True)
    if not headless and not webbrowser.open_new_tab(base):
        sys.exit('请在浏览器打开 '+base)
if __name__=='__main__':start()
