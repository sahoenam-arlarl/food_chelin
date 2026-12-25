"""후보 업체의 사진을 내려받아 한 장으로 모아 본다. 사용법: python3 sheet.py 부산 <빈 폴더> <id> ..."""
import json,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
region,out,*ids=sys.argv[1:]
P=json.load(open(f'pool/{region}.json'))['shops']; u=[]
for c in ids:
    s=P[c]; print(c,s['name'],s['address'],s['lat'],s['lon'],'|',s['hours'],'|',s['closed'],'|',s['main'],'|',s['menu'])
    for n,x in enumerate({p['url']:p for p in s['photos']}.values()): u.append((f'{out}/{c}-{n}.jpg',x['url'].replace('http://','https://'),x['license']))
def g(t):
    for n in range(4):  # 사진 서버가 가끔 연결을 끊는다
        try: b=urllib.request.urlopen(urllib.request.Request(t[1],headers={'User-Agent':'food-card-maker/1.0'}),timeout=10).read(); break
        except OSError:
            if n==3: raise
            time.sleep(1+n)
    open(t[0],'wb').write(b)
list(ThreadPoolExecutor(4).map(g,u))
W=Image.new('RGB',(6*300,((len(u)-1)//6+1)*225),'white'); d=ImageDraw.Draw(W)
for i,(f,_,l) in enumerate(u):
    im=Image.open(f).convert('RGB'); z=im.size; im.thumbnail((296,200)); W.paste(im,(i%6*300,i//6*225)); d.text((i%6*300+4,i//6*225+206),f"{f.split('/')[-1]} {l} {z}",fill='black')
W.save(out+'/sheet.png')
