"""Banc pédagogique uniquement. Trois interfaces virtuelles dans un processus."""
import can, paho.mqtt.client as mqtt
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import struct,json,time,sys,webbrowser,threading,queue,csv,io,pathlib
TOPIC='wokwi/acc/can3'
def send(bus,ident,data):
    bus.send(can.Message(arbitration_id=ident,is_extended_id=False,data=data,check=True))

class Radar:
    def __init__(self,bus):
        self.bus,self.counter,self.state=bus,0,0
    def emit(self,v,u,d):
        ttc=min(99.99,d/(v-u)) if v-u>.05 else 99.99
        target=2 if d<.3 or ttc<=1.5 else int(ttc<=2.5)
        if target>=self.state or ttc>(1.7 if self.state==2 else 2.7):
            self.state=target
        send(self.bus,0x120,struct.pack('>HHHBB',round(v*360),min(65535,round(d*100)),round(ttc*100),self.state,self.counter))
        self.counter=(self.counter+1)%16

class Brake:
    def __init__(self,bus):
        self.bus,self.counter,self.last=bus,0,None
        self.a=0
    def step(self,t,u,test):
        while (m:=self.bus.recv(0)) is not None:
            if m.arbitration_id==0x120 and len(m.data)==8:
                self.last=t
                speed,dist,_,self.state,_=struct.unpack('>HHHBB',m.data)
                v=speed/360
                # u est fourni par le modèle du véhicule de tête
                self.request=0 if test else max(-3,min(2,.8*(25-v),.35*(dist/100-5-2*v)+.85*(u-v)))
        if t%20:return
        fault=self.last is None or t-self.last>=150
        self.a=0 if fault else -3 if self.state==2 else self.request
        angle=round(-30*self.a) if self.a<-.1 else 0
        send(self.bus,0x250,bytes([int(angle>0),angle,2 if fault else int(angle>0),self.counter]))
        self.counter=(self.counter+1)%16

class Gateway:
    def __init__(self,bus,log):
        self.bus,self.log,self.seq=bus,log,0
    def read(self,t,u,a,mode):
        while (m:=self.bus.recv(0)) is not None:
            self.log.writerow([t,format(m.arbitration_id,'03X'),m.dlc,m.data.hex().upper()])
            if m.arbitration_id==0x120:self.r,self.last=bytes(m.data),t
            if m.arbitration_id==0x250:self.b=bytes(m.data)
        if t%20:return
        self.seq+=1
        v,d,ttc,e,cr=struct.unpack('>HHHBB',self.r)
        f,angle,s,cf=self.b
        return dict(seq=self.seq,v=v/100,u=round(3.6*u,2),d=d/100,ref=round(5+v/180,2),
                    a=round(a,3),mode=mode,ttc=ttc/100,etat=3 if s==2 else e,age=t-self.last,
                    frein=f,angle=angle,cr=cr,cf=cf)

def lead(ms):
    return 25-max(0,min(10,(ms-5000)/500,(30000-ms)/500))

class Bench:
    def __init__(self,file):
        self.buses=[can.Bus(interface='virtual',channel='acc6') for _ in range(3)]
        for b,id in zip(self.buses,[0x700,0x120]):
            b.set_filters([dict(can_id=id,can_mask=0x7ff)])
        w=csv.writer(file); w.writerow(['ms','ID','DLC','DATA'])
        self.r=Radar(self.buses[0]); self.f=Brake(self.buses[1]); self.g=Gateway(self.buses[2],w)
        self.t=0; self.command('auto')
    def command(self,c):
        if c=='cut':
            if self.t:self.loss=not self.loss
            return
        if c.startswith('u='):
            if self.scenario!='manual':self.command('manual')
            self.target=int(c[2:])/3.6
            return
        self.scenario=c; self.start=self.t; self.loss=False
        self.v=self.target=25; self.d=55; self.r.state=0
    def step(self):
        t=self.t; ms=t-self.start; c=self.scenario
        if c=='auto' and ms>=46000:self.command('auto');ms=0
        test=c not in ('auto','manual')
        if test:
            k=[0,1,2,2,0][min(ms//10000,4)] if c=='demo' else int(c)
            self.v=1;self.d=3-k;u=0
        else:u=lead(ms) if c=='auto' else self.target
        lost=self.loss or (c=='demo' and 30000<=ms<40000)
        if t%50==0 and not lost:self.r.emit(self.v,u,self.d)
        self.f.step(t,u,test)
        o=self.g.read(t,u,self.f.a,2 if test else int(c=='manual'))
        if not test and not lost:
            nxt=max(0,self.v+.01*self.f.a)
            self.d=max(0,self.d+.01*(u-(self.v+nxt)/2))
            self.v=nxt
        self.t+=10
        if o:return dict(o=o,ms=ms,c=c,lost=lost,r=self.g.r.hex().upper(),b=self.g.b.hex().upper())
    def close(self):
        for b in self.buses:b.shutdown()

def test():
    buf=io.StringIO(); bench=Bench(buf)
    try:
        auto=[s['o'] for _ in range(4600) if (s:=bench.step())]
        assert min(o['d'] for o in auto)>34 and min(o['v'] for o in auto)<55 and auto[-1]['v']>89
        bench.command('demo'); states=[]
        for i in range(5000):
            s=bench.step()
            if not s:continue
            o=s['o'];e=o['etat']
            if not states or e!=states[-1][1]:states.append((i*10,e))
            assert o['angle']==90*(e==2)
        assert states==[(0,0),(10000,1),(20000,2),(30100,3),(40000,0)],states
        rows=buf.getvalue().splitlines()
        for id,n in [('120',1720),('250',4800)]:
            data=[r for r in rows if ','+id+',' in r]
            assert len(data)==n and all(int(r[-2:],16)==i%16 for i,r in enumerate(data))
        print('PASS',states,'min m',min(o['d'] for o in auto),'final km/h',auto[-1]['v'])
    finally:bench.close()

commands=queue.Queue()
snapshot=b'{}'
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,body,mime):
        self.send_response(200);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store')
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path=='/':self.reply(pathlib.Path(__file__).with_name('index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/state':self.reply(snapshot,'application/json')
        else:self.send_error(404)
    def do_POST(self):
        c=self.path[1:]
        if self.headers.get('X-ACC')!='6' or c not in ['0','1','2','cut','auto','manual','demo']+['u='+str(i) for i in range(54,91)]:
            self.send_error(400);return
        commands.put(c);self.reply(b'OK','text/plain')

def main():
    global snapshot
    server=ThreadingHTTPServer(('127.0.0.1',8766),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect_async('127.0.0.1',1883);client.loop_start()
    url='http://127.0.0.1:8766/'
    print(url,'| Ctrl+C pour arreter')
    webbrowser.open(url)
    with open('CAN6_'+str(time.time_ns())+'.csv','w',newline='') as file:
        bench=Bench(file);deadline=time.monotonic();prev=None
        try:
            while True:
                if bench.t%100==0:
                    while not commands.empty():bench.command(commands.get())
                s=bench.step()
                if s:
                    o=s['o'];s['mqtt']=client.is_connected()
                    if s['mqtt'] and (o['etat']!=prev or o['seq']%10==1):
                        client.publish(TOPIC,json.dumps(o))
                    prev=o['etat'];snapshot=json.dumps(s).encode()
                    if o['seq']%50==1:file.flush()
                deadline=max(deadline+.01,time.monotonic()-.1)
                time.sleep(max(0,deadline-time.monotonic()))
        except KeyboardInterrupt:pass
        finally:bench.close();client.disconnect();client.loop_stop();server.shutdown()
if __name__=='__main__':
    test() if '--test' in sys.argv else main()
