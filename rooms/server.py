"""Sitefold + Hisaab demonstration relay. One process, two-hour, disposable rooms."""
import datetime, json, os, secrets, threading, time, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ORIGINS = set(os.getenv("ORIGINS", "https://saumyadeep-gain.onrender.com").split(","))
ROOMS = {}
LOCK = threading.Lock()
TTL = 7200
def require(ok):
    if not ok:
        raise ValueError("Invalid workspace")
def string(s,n):
    require(type(s)==str and 0<len(s.strip())<=n)
def integer(i,l,h):
    require(type(i)==int and l<=i<=h)
def date(s):
    string(s,10)
    require(datetime.date.fromisoformat(s).isoformat()==s and "2000"<=s<"2100")
def validate(k,d):
    require(type(d)==dict and type(d['sample'])==bool)
    if k=="split":
        require(set(d)=={"people","budget","entries","sample"})
        p=d["people"]
        require(type(p)==list and 2<=len(p)<=20 and len(set(p))==len(p))
        for member in p: string(member,60)
        integer(d["budget"],1,10**12)
        require(type(d["entries"])==list and len(d["entries"])<=350)
        for x in d["entries"]:
            require(set(x)=={"title","amt","cat","paid","who","date"})
            string(x["title"],65)
            date(x["date"])
            integer(x["amt"],1,10**12)
            integer(x["paid"],0,len(p)-1)
            integer(x["cat"],-1,5)
            ids=x["who"]
            require(type(ids)==list and len(ids)>0 and len(set(ids))==len(ids))
            for i in ids: integer(i,0,len(p)-1)
            if x['cat']==-1: require(len(ids)==1 and ids[0]!=x['paid'])
    else:
        require(k=="site" and set(d)=={"items","name","sample","log"})
        string(d['name'],50)
        require(type(d['items'])==list and len(d["items"])<=200 and type(d['log'])==list and len(d['log'])<=600)
        for x in d["log"]:
            require(set(x)=={'at','msg'})
            string(x["at"],32)
            string(x["msg"],350)
        nodes={}
        for x in d["items"]:
            require(set(x)=={'id','title','owner','due','type','state','rev','dep'})
            integer(x['id'],1,100000)
            require(x["id"] not in nodes)
            nodes[x["id"]]=x
            for key in ["state","type"]: integer(x[key],0,2)
            integer(x["rev"],1,100000)
            integer(x["dep"],0,100000)
            string(x["title"],85)
            string(x["owner"],45)
            date(x["due"])
        for i in nodes:
            seen=set()
            while i:
                require(i not in seen and i in nodes)
                seen.add(i)
                x=nodes[i]
                i=x["dep"]
                if i and x["state"]==2: require(nodes[i]["state"]==2)
class Relay(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def setup(self):
        super().setup()
        self.connection.settimeout(10)
    def reply(self,status,d=None):
        raw=json.dumps(d,separators=(',',':')).encode() if d is not None else b''
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Vary","Origin")
        if self.headers.get("Origin") in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Access-Control-Allow-Headers","authorization, content-type")
            self.send_header("Access-Control-Allow-Methods","POST, GET, PUT, OPTIONS")
            self.send_header("Access-Control-Max-Age","600")
        self.end_headers()
        self.wfile.write(raw)
    def do_OPTIONS(self): self.reply(204)
    def handle_room(self):
        if self.command=='GET' and self.path in ('/','/healthz'): return self.reply(200,{"status":"ready"})
        if self.path not in ("/site","/split") or self.headers.get("Origin") not in ORIGINS: return self.reply(403)
        k=self.path[1:]
        try:
            if self.command!='GET':
                size=int(self.headers.get('Content-Length',0))
                if not 0<size<=65536: return self.reply(413)
                d=json.loads(self.rfile.read(size))
                validate(k,d['data'])
                if self.command=='PUT': integer(d["v"],1,10000000)
        except (KeyError,ValueError,TypeError,RecursionError,IndexError): return self.reply(400)
        key=(k,self.headers.get("Authorization","").removeprefix("Bearer "))
        with LOCK:
            now=time.monotonic()
            for old,room in list(ROOMS.items()):
                if room["end"]<=now: del ROOMS[old]
            status=200
            if self.command=="POST":
                if len(ROOMS)>=128: status,ans=429,None
                else:
                    token=secrets.token_urlsafe(24)
                    ROOMS[(k,token)]={"end":now+TTL,"v":1,"data":d["data"]}
                    status,ans=201,dict(token=token,v=1)
            elif key not in ROOMS: status,ans=404,None
            else:
                room=ROOMS[key]
                if self.command=="PUT":
                    if d['v']!=room['v']: status=409
                    else: room.update(data=d["data"],v=room['v']+1)
                ans=dict(v=room['v'],data=room['data'],ttl=int(room['end']-now))
        self.reply(status,ans)
    do_GET=do_POST=do_PUT=handle_room
def cleanup():
    while True:
        time.sleep(30)
        with LOCK:
            for key,room in list(ROOMS.items()):
                if room['end']<=time.monotonic(): del ROOMS[key]
if __name__=="__main__":
    threading.Thread(target=cleanup,daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0",int(os.getenv("PORT","8080"))),Relay).serve_forever()
