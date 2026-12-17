import csv, sys, pathlib, cantools
P=pathlib.Path
db=cantools.database.load_file(str(P(__file__).with_name('ACC_V6.dbc')),strict=True)
def decode(i,h):
    m=db.get_message_by_frame_id(i)
    raw=bytes.fromhex(h)
    v=m.decode(raw,decode_choices=False)
    if m.encode(v)!=raw: raise ValueError("Bits reserves ou longueur incorrects")
    return m,v
for i,h,values,period in [(288,'0168012C012C000F',[3.6,3,3,0,15],50),(592,'00000002',[0,0,0,2],20)]:
    m,v=decode(i,h)
    assert list(v.values())==values and m.cycle_time==period
    print(hex(i),v)
files=list(P('.').glob('CAN6_*.csv'))
p=P(sys.argv[1]) if len(sys.argv)>1 else max(files,key=lambda x:x.stat().st_mtime) if files else P('exemple.csv')
print("Lecture",p)
last={}; counts={288:0,592:0}; jumps=gaps=0
out=p.with_suffix('.decode.txt')
with p.open(encoding='utf-8-sig') as f,out.open('w',encoding='utf-8') as g:
    for row in csv.DictReader(f):
        t=int(row['ms']);i=int(row['ID'],16)
        m,v=decode(i,row['DATA'])
        if int(row['DLC'])!=m.length:raise ValueError(row)
        c=v['AliveCounter'];counts[i]+=1
        if i in last:
            old,n=last[i]
            if c!=(n+1)%16:
                jumps+=1;print(t,m.name,'saut compteur',n,c,file=g)
            if t-old!=m.cycle_time:
                gaps+=1;print(t,m.name,'intervalle ms',t-old,file=g)
        last[i]=(t,c)
        print(t,m.name,v,file=g)
print('Radar',counts[288],'Frein',counts[592],'Sauts compteur',jumps,'Intervalles hors periode',gaps)
print('Une coupure radar volontaire produit un intervalle long. Details :',out)
