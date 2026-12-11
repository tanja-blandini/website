import json,sys,base64,os,re,hashlib
out=sys.argv[1]; mapf=sys.argv[2]
m=json.load(open(mapf)) if os.path.exists(mapf) else {}
os.makedirs(out,exist_ok=True)
for f in sys.argv[3:]:
    for u,v in json.load(open(f)).items():
        mid=u.split('/media/')[1]
        stem=re.sub(r'~mv2.*$','',re.sub(r'\.[a-z]+$','',mid,flags=re.I))
        ext={'image/jpeg':'jpg','image/png':'png','image/gif':'gif','image/webp':'webp'}.get(v['type'],'jpg')
        name=f'{stem}.{ext}'
        open(os.path.join(out,name),'wb').write(base64.b64decode(v['data']))
        m[u]='/images/blog/'+name
json.dump(m,open(mapf,'w'),indent=0)
print(len(m))
