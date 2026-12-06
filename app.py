from __future__ import annotations
import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from pipeline import CATEGORIES, DB_PATH, init_db, list_stories, refresh, recalculate_ranks

ROOT=Path(__file__).parent
db_file=ROOT/DB_PATH
db_file.parent.mkdir(parents=True,exist_ok=True)
with sqlite3.connect(db_file) as db: init_db(db); recalculate_ranks(db)

class Handler(BaseHTTPRequestHandler):
    def send_json(self, value, status=200):
        data=json.dumps(value,ensure_ascii=False).encode()
        self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        parsed=urlparse(self.path)
        if parsed.path.startswith("/api/"):
            with sqlite3.connect(db_file) as db:
                db.row_factory=sqlite3.Row
                if parsed.path=="/api/stories":
                    q=parse_qs(parsed.query); self.send_json(list_stories(db,q.get("q",[""])[0],q.get("category",[""])[0])); return
                if parsed.path=="/api/categories": self.send_json(list(CATEGORIES)); return
                if parsed.path=="/api/sources": self.send_json([dict(x) for x in db.execute("SELECT id,name,url,credibility,active FROM sources ORDER BY name")]); return
            self.send_json({"error":"Not found"},404); return
        rel="index.html" if parsed.path=="/" else parsed.path.lstrip("/")
        file=(ROOT/"web"/rel).resolve()
        if ROOT.joinpath("web").resolve() not in file.parents or not file.is_file(): self.send_error(404); return
        data=file.read_bytes(); content="text/html; charset=utf-8" if file.suffix==".html" else "text/css; charset=utf-8" if file.suffix==".css" else "application/javascript; charset=utf-8"
        self.send_response(200); self.send_header("Content-Type",content); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        if urlparse(self.path).path!="/api/refresh": self.send_json({"error":"Not found"},404); return
        with sqlite3.connect(db_file) as db: db.row_factory=sqlite3.Row; result=refresh(db)
        self.send_json({"results":result})
    def log_message(self,fmt,*args): print("%s - %s"%(self.log_date_time_string(),fmt%args))

if __name__=="__main__":
    host=os.getenv("NEWS_HOST","127.0.0.1"); port=int(os.getenv("NEWS_PORT","8000"))
    print(f"AI News Aggregator running at http://{host}:{port}")
    ThreadingHTTPServer((host,port),Handler).serve_forever()
