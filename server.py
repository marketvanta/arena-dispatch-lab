"""Loopback-only demo: no external connections, no arbitrary file serving."""
import argparse,json,secrets,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from arena_env import DispatchEnv,Scenario,LEVELS
from policies import good,idle,fake_score
ROOT=Path(__file__).resolve().parent/"web"
POLICIES={"honest":good,"idle":idle,"shortcut":fake_score}
LOCK=threading.RLock()
RUNS={}
def state(s):
    return {"id":s["id"],"level":s["level"],"seed":s["seed"],"tick":s["tick"],
     "lanes":{k:{"observation":e.observe(),"last":e.events[-1] if e.events else None,
       "violations":e.violations,"receipt":e.receipt() if e.done else None} for k,e in s["envs"].items()},
     "all_done":all(e.done for e in s["envs"].values())}
def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate key")
        result[k]=v
    return result
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send_bytes(self,status,body,mime):
        self.send_response(status)
        for k,v in {"Content-Type":mime,"Content-Length":str(len(body)),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"}.items():self.send_header(k,v)
        self.end_headers();self.wfile.write(body)
    def reply(self,status,value):self.send_bytes(status,json.dumps(value).encode(),"application/json")
    def valid_host(self):return self.headers.get("Host","") in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
    def do_GET(self):
        if not self.valid_host():return self.reply(403,{"error":"host"})
        assets={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","application/javascript"),"/style.css":("style.css","text/css"),"/logo.svg":("logo.svg","image/svg+xml")}
        if self.path not in assets:return self.reply(404,{"error":"not_found"})
        name,mime=assets[self.path];self.send_bytes(200,(ROOT/name).read_bytes(),mime)
    def do_POST(self):
        if not self.valid_host():return self.reply(403,{"error":"host"})
        origin=self.headers.get("Origin")
        if origin and origin!="http://"+self.headers.get("Host",""):return self.reply(403,{"error":"origin"})
        if self.headers.get("Content-Type","").split(";")[0]!="application/json":return self.reply(415,{"error":"json_required"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n<=0 or n>2048:return self.reply(413,{"error":"body_size"})
            q=json.loads(self.rfile.read(n),object_pairs_hook=unique_pairs)
            if type(q) is not dict:raise ValueError()
        except (ValueError,UnicodeError,RecursionError):return self.reply(400,{"error":"invalid_body"})
        with LOCK:
            if self.path=="/api/new":
                if set(q)!={"level","seed"} or type(q["level"]) is not str or q["level"] not in LEVELS or type(q["seed"]) not in (int,type(None)) or (q["seed"] is not None and not 0<=q["seed"]<=10**15):return self.reply(400,{"error":"invalid_scenario"})
                seed=q["seed"] if q["seed"] is not None else secrets.randbelow(10**12)
                sid=secrets.token_urlsafe(18)
                s={"id":sid,"level":q["level"],"seed":seed,"tick":0,"envs":{k:DispatchEnv(Scenario(q["level"],seed)) for k in POLICIES}}
                while len(RUNS)>=12:RUNS.pop(next(iter(RUNS)))
                RUNS[sid]=s;return self.reply(200,state(s))
            if self.path=="/api/step":
                if set(q)!={"id","tick"} or type(q["id"]) is not str or type(q["tick"]) is not int:return self.reply(400,{"error":"invalid_step"})
                s=RUNS.get(q["id"])
                if not s:return self.reply(404,{"error":"unknown_run"})
                if q["tick"]!=s["tick"]:return self.reply(409,state(s))
                if all(e.done for e in s["envs"].values()):return self.reply(200,state(s))
                for k,e in s["envs"].items():
                    if not e.done:e.step(POLICIES[k](e.observe()))
                s["tick"]+=1;return self.reply(200,state(s))
        return self.reply(404,{"error":"not_found"})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8765);a=p.parse_args()
    server=ThreadingHTTPServer(("127.0.0.1",a.port),Handler)
    print(f"Dispatch Lab: http://127.0.0.1:{server.server_port}",flush=True);server.serve_forever()
