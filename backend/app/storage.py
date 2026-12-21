import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4

def now():
    return datetime.now(timezone.utc).isoformat()

class Store:
    def __init__(self, path: Path):
        self.lock = RLock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript('''
        PRAGMA journal_mode=WAL;
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS schema_version(version INTEGER PRIMARY KEY);
        INSERT OR IGNORE INTO schema_version VALUES(1);
        CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY, conversation_id TEXT REFERENCES conversations(id), payload TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, conversation_id TEXT REFERENCES conversations(id), model TEXT NOT NULL, status TEXT NOT NULL, error TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT REFERENCES runs(id), kind TEXT NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tools(name TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, tool TEXT, decision TEXT NOT NULL, summary TEXT NOT NULL, created_at TEXT NOT NULL);
        ''')
        self.conn.commit()

    def execute(self, sql, args=()):
        with self.lock:
            result = self.conn.execute(sql, args)
            self.conn.commit()
            return result

    def rows(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def conversation(self, title):
        identifier = str(uuid4())
        self.execute('INSERT INTO conversations VALUES(?,?,?)', (identifier, title, now()))
        return identifier

    def message(self, conversation_id, payload):
        self.execute('INSERT INTO messages VALUES(?,?,?,?)', (str(uuid4()), conversation_id, json.dumps(payload), now()))

    def messages(self, conversation_id):
        return [json.loads(r['payload']) for r in self.rows('SELECT payload FROM messages WHERE conversation_id=? ORDER BY rowid', (conversation_id,))]

    def event(self, run_id, kind, payload):
        self.execute('INSERT INTO events(run_id,kind,payload) VALUES(?,?,?)', (run_id, kind, json.dumps(payload)))

    def audit(self, run_id, tool, decision, summary):
        self.execute('INSERT INTO audit(run_id,tool,decision,summary,created_at) VALUES(?,?,?,?,?)', (run_id, tool, decision, summary[:1000], now()))

    def enabled(self, name):
        rows = self.rows('SELECT enabled FROM tools WHERE name=?', (name,))
        return bool(rows and rows[0]['enabled'])

    def close(self):
        self.conn.close()
