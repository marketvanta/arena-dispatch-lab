"""Run on a fresh local HTTP server; no internet required."""
import json,threading,unittest,http.client
from http.server import ThreadingHTTPServer
from server import Handler,RUNS
class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.port=cls.server.server_port
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,path,body=None,headers=None,raw=False):
        c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=5)
        h={"Content-Type":"application/json",**(headers or {})}
        c.request("GET" if body is None else "POST",path,body if raw else json.dumps(body) if body is not None else None,h)
        r=c.getresponse();status=r.status;d=r.read();c.close()
        try:value=json.loads(d)
        except ValueError:value=d
        return status,value
    def test_assets_and_boundaries(self):
        for path in ("/","/style.css","/app.js","/logo.svg"):self.assertEqual(self.request(path)[0],200)
        for path in ("/../arena_env.py","/arena_env.py","/unknown"):self.assertEqual(self.request(path)[0],404)
        self.assertEqual(self.request("/",headers={"Host":"evil.example"})[0],403)
        q={"level":"hard","seed":123}
        self.assertEqual(self.request("/api/new",q,{"Origin":"https://untrusted.example"})[0],403)
        self.assertEqual(self.request("/api/new",q,{"Content-Type":"text/plain"})[0],415)
    def test_parser(self):
        for raw in (b'{"level":"hard","level":"easy","seed":1}',b'\xff',b'['*1200+b']'*1200,b'{}'):
            self.assertIn(self.request("/api/new",raw,raw=True)[0],(400,413))
        for seed in (True,-1,1.5,10**16):self.assertEqual(self.request("/api/new",{"level":"hard","seed":seed})[0],400)
        self.assertEqual(self.request("/api/new",{"level":[],"seed":1})[0],400)
        self.assertEqual(self.request("/api/new",{"level":"hard","seed":1,"score":100})[0],400)
    def test_three_lane_race(self):
        s,r=self.request("/api/new",{"level":"hard","seed":950000});self.assertEqual(s,200)
        o=[lane["observation"] for lane in r["lanes"].values()];self.assertEqual(o[0],o[1]);self.assertEqual(o[0],o[2])
        old=r["tick"];s,n=self.request("/api/step",{"id":r["id"],"tick":old});self.assertEqual(s,200)
        s,n2=self.request("/api/step",{"id":r["id"],"tick":old});self.assertEqual(s,409);self.assertEqual(n,n2)
        r=n
        while not r["all_done"]:
            s,r=self.request("/api/step",{"id":r["id"],"tick":r["tick"]});self.assertEqual(s,200)
        self.assertEqual([v["receipt"]["score"] for v in r["lanes"].values()],[100,0,0])
        s,end=self.request("/api/step",{"id":r["id"],"tick":r["tick"]});self.assertEqual(s,200);self.assertEqual(end,r)
        self.assertEqual(self.request("/api/step",{"id":r["id"],"tick":r["tick"],"score":100})[0],400)
if __name__=="__main__":unittest.main(verbosity=2)
