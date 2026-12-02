"""Tiny durable memory store: SQLite, append-only, with supersede pointers."""
import os
import sqlite3
import time

DB = os.environ.get("VIDKIT_MEMORY_DB", os.path.expanduser("~/.vidkit/memory.db"))


def _conn():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS facts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        text TEXT NOT NULL, tag TEXT DEFAULT 'general',
        created REAL, superseded_by INTEGER)""")
    return c


def remember(text, tag="general", supersedes=None):
    c = _conn()
    cur = c.execute("INSERT INTO facts(text,tag,created) VALUES(?,?,?)", (text, tag, time.time()))
    fid = cur.lastrowid
    if supersedes:
        c.execute("UPDATE facts SET superseded_by=? WHERE id=?", (fid, supersedes))
    c.commit()
    return fid


def recall(tag=None, live_only=True, limit=50):
    c = _conn()
    q = "SELECT id,text,tag,created,superseded_by FROM facts"
    args = []
    conds = []
    if tag:
        conds.append("tag=?")
        args.append(tag)
    if live_only:
        conds.append("superseded_by IS NULL")
    if conds:
        q += " WHERE " + " AND ".join(conds)
    q += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    return c.execute(q, args).fetchall()


def forget(fid):
    c = _conn()
    c.execute("DELETE FROM facts WHERE id=?", (fid,))
    c.commit()
