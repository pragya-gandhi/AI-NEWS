"""Dependency-free prototype pipeline for AI news stories."""
from __future__ import annotations

import hashlib
import html
import math
import re
import sqlite3
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urlparse

DB_PATH = "data/news.db"
CATEGORIES = {
    "Research": ("research", "paper", "arxiv", "benchmark", "study", "model"),
    "Models & Releases": ("release", "launch", "model", "open-source", "weights", "gpt", "llama"),
    "Business": ("funding", "investment", "startup", "revenue", "acquisition", "company"),
    "Policy & Safety": ("policy", "safety", "regulation", "risk", "governance", "law"),
    "Healthcare": ("health", "medical", "clinical", "diagnosis", "patient"),
    "Education": ("education", "student", "school", "classroom", "learning"),
    "Robotics": ("robot", "robotics", "autonomous", "humanoid"),
    "Computer Vision": ("vision", "image", "video", "visual", "detection"),
    "Language & NLP": ("language", "text", "nlp", "translation", "speech", "chatbot"),
    "AI Infrastructure": ("chip", "gpu", "compute", "cloud", "datacenter", "infrastructure"),
    "General AI": (),
}
STOP = set("a an and are as at be by for from in into is it of on or that the their this to with after new its has have will can".split())


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []
    def handle_data(self, data): self.parts.append(data)


def clean_text(value: str) -> str:
    parser = TextExtractor()
    try: parser.feed(value or "")
    except Exception: pass
    text = html.unescape(" ".join(parser.parts) if parser.parts else value or "")
    return re.sub(r"\s+", " ", text).strip()


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP]


def cosine_tfidf(a: str, b: str) -> float:
    """Cosine similarity over a two-document TF-IDF vocabulary."""
    ta, tb = Counter(tokens(a)), Counter(tokens(b))
    vocab = ta.keys() | tb.keys()
    if not vocab: return 0.0
    va, vb = {}, {}
    for term in vocab:
        df = int(term in ta) + int(term in tb)
        idf = math.log(1 + 2 / (1 + df)) + 1
        va[term] = ta[term] * idf
        vb[term] = tb[term] * idf
    dot = sum(va[t] * vb[t] for t in vocab)
    na = math.sqrt(sum(x*x for x in va.values())); nb = math.sqrt(sum(x*x for x in vb.values()))
    return dot / (na * nb) if na and nb else 0.0


def classify(text: str) -> str:
    words = set(tokens(text))
    scores = {cat: sum(1 for term in terms if term in words) for cat, terms in CATEGORIES.items() if cat != "General AI"}
    if not scores or max(scores.values(), default=0) == 0: return "General AI"
    return max(scores, key=lambda c: (scores[c], c))


def parse_date(value: str) -> str:
    if value:
        try:
            d = parsedate_to_datetime(value)
            if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
            return d.astimezone(timezone.utc).isoformat()
        except Exception:
            try: return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).isoformat()
            except Exception: pass
    return datetime.now(timezone.utc).isoformat()


def init_db(conn: sqlite3.Connection):
    conn.row_factory = sqlite3.Row
    conn.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT UNIQUE NOT NULL, credibility REAL NOT NULL DEFAULT 0.7, active INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS stories(id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, summary TEXT NOT NULL, created_at TEXT NOT NULL, rank REAL NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS articles(id INTEGER PRIMARY KEY, story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE, source_id INTEGER REFERENCES sources(id), title TEXT NOT NULL, url TEXT UNIQUE NOT NULL, body TEXT NOT NULL, published_at TEXT NOT NULL, content_hash TEXT UNIQUE NOT NULL);
    CREATE INDEX IF NOT EXISTS idx_articles_story ON articles(story_id);
    """)
    seeds = [("MIT News - AI", "https://news.mit.edu/rss/topic/artificial-intelligence2"), ("Google AI Blog", "https://blog.research.google/feeds/posts/default?alt=rss"), ("Hugging Face Blog", "https://huggingface.co/blog/feed.xml")]
    for name, url in seeds:
        conn.execute("INSERT OR IGNORE INTO sources(name,url,credibility) VALUES(?,?,?)", (name,url,0.8))
    conn.commit()


def parse_feed(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    entries = root.findall(".//item")
    if not entries:
        entries = [e for e in root.iter() if e.tag.rsplit("}",1)[-1] == "entry"]
    out = []
    for e in entries:
        fields = {}
        for child in e:
            key = child.tag.rsplit("}",1)[-1].lower()
            if key == "link":
                val = child.attrib.get("href", "") or child.text or ""
            else: val = "".join(child.itertext())
            fields.setdefault(key, val)
        title = clean_text(fields.get("title", "")); url = fields.get("link", "").strip()
        body = clean_text(fields.get("description", "") or fields.get("summary", "") or fields.get("content", ""))
        if title and url and urlparse(url).scheme in ("http", "https"):
            out.append({"title":title, "url":url, "body":body or title, "published_at":parse_date(fields.get("pubdate", "") or fields.get("published", "") or fields.get("updated", ""))})
    return out


def summary_for(title: str, body: str) -> str:
    text = clean_text(body)
    sentences = re.split(r"(?<=[.!?])\s+", text)
    picked = [s for s in sentences if len(s.split()) >= 5][:3]
    return " ".join(picked)[:600] if picked else title


def add_article(conn, article, source_id, credibility, threshold=0.20):
    h = hashlib.sha256((article["title"] + " " + article["body"]).encode("utf-8")).hexdigest()
    if conn.execute("SELECT 1 FROM articles WHERE url=? OR content_hash=?", (article["url"],h)).fetchone(): return False
    candidate = None
    for story in conn.execute("SELECT s.id,s.title,a.body FROM stories s JOIN articles a ON a.story_id=s.id GROUP BY s.id ORDER BY s.id DESC LIMIT 300"):
        sim = cosine_tfidf(article["title"]+" "+article["body"], story["title"]+" "+story["body"])
        if sim >= threshold and (candidate is None or sim > candidate[0]): candidate=(sim,story["id"])
    now = datetime.now(timezone.utc).isoformat()
    if candidate:
        story_id=candidate[1]
        conn.execute("UPDATE stories SET created_at=MIN(created_at,?) WHERE id=?",(article["published_at"],story_id))
    else:
        category=classify(article["title"]+" "+article["body"])
        cur=conn.execute("INSERT INTO stories(title,category,summary,created_at) VALUES(?,?,?,?)",(article["title"],category,summary_for(article["title"],article["body"]),article["published_at"]))
        story_id=cur.lastrowid
    conn.execute("INSERT INTO articles(story_id,source_id,title,url,body,published_at,content_hash) VALUES(?,?,?,?,?,?,?)",(story_id,source_id,article["title"],article["url"],article["body"],article["published_at"],h))
    conn.commit(); return True


def refresh(conn):
    result=[]
    for source in conn.execute("SELECT * FROM sources WHERE active=1"):
        try:
            req=urllib.request.Request(source["url"],headers={"User-Agent":"AINewsAggregator/0.1 (+local student prototype)"})
            with urllib.request.urlopen(req,timeout=12) as response: items=parse_feed(response.read(3_000_000))
            added=sum(add_article(conn,item,source["id"],source["credibility"]) for item in items)
            result.append({"source":source["name"],"fetched":len(items),"added":added,"error":None})
        except Exception as exc: result.append({"source":source["name"],"fetched":0,"added":0,"error":str(exc)[:180]})
    recalculate_ranks(conn)
    return result


def recalculate_ranks(conn):
    now=datetime.now(timezone.utc)
    for row in conn.execute("SELECT id,created_at FROM stories"):
        try: age=max(0,(now-datetime.fromisoformat(row["created_at"])).total_seconds()/3600)
        except Exception: age=0
        count=conn.execute("SELECT COUNT(*) FROM articles WHERE story_id=?",(row["id"],)).fetchone()[0]
        trust=conn.execute("SELECT AVG(COALESCE(s.credibility,0.6)) FROM articles a LEFT JOIN sources s ON s.id=a.source_id WHERE a.story_id=?",(row["id"],)).fetchone()[0] or 0.6
        score=0.55*math.exp(-math.log(2)*age/24)+0.25*trust+0.20*min(count/4,1)
        conn.execute("UPDATE stories SET rank=? WHERE id=?",(score,row["id"]))
    conn.commit()


def list_stories(conn, query="", category=""):
    sql="SELECT * FROM stories WHERE 1=1"; args=[]
    if query: sql+=" AND (title LIKE ? OR summary LIKE ?)"; args += [f"%{query}%",f"%{query}%"]
    if category: sql+=" AND category=?"; args.append(category)
    rows=conn.execute(sql+" ORDER BY rank DESC,created_at DESC LIMIT 100",args).fetchall()
    result=[]
    for r in rows:
        a=conn.execute("SELECT a.title,a.url,a.published_at,COALESCE(s.name,'Unknown source') source FROM articles a LEFT JOIN sources s ON s.id=a.source_id WHERE a.story_id=? ORDER BY a.published_at DESC",(r["id"],)).fetchall()
        result.append({**dict(r),"sources":[dict(x) for x in a]})
    return result
