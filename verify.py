import hashlib,sys,math,zipfile,io,csv,json
sys.path.insert(0,'vendor')
import png
def verify(filename,specs):
    results=[]
    with zipfile.ZipFile(filename) as z:
        rows=list(csv.reader(io.TextIOWrapper(z.open('来源表.csv'),encoding='utf-8-sig')))
        assert len(rows)==10
        for i,row in enumerate(rows[1:]):
            name=row[0]+'.png'
            b=z.read(name)
            assert hashlib.sha256(b).hexdigest()==row[-1]
            x,y,content,info=png.Reader(bytes=b).read()
            w,h,bleed,safe=specs[i%3]
            ppm=info['physical'].x
            mm=[round(v/ppm*1000,3) for v in [x,y]]
            assert ppm==11811 and b'AIGC' in b and row[8] and row[9] and row[10] and abs(mm[0]-w-2*bleed)<.09 and abs(mm[1]-h-2*bleed)<.09
            assert sum(1 for _ in content)==y
            results.append(dict(file=name,px=[x,y],mm=mm,dpi=ppm*.0254,source=row[9]))
    return results
if __name__=='__main__':
    report=verify('样例/九件印刷稿.zip',[[148,100,3,4],[220,260,3,4],[70,50,3,4]])
    report+=verify('样例/换题及改尺寸.zip',[[148,100,3,4],[220,260,3,4],[80,60,2,4]])
    print(json.dumps(report,ensure_ascii=False))
