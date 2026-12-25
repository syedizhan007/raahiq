"""Append-only fare reports. Reviews live in the separate curated CSV."""
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

def submit(routes,leg,amount,db=None):
    k,i,j=leg
    if not (1<=i<j<=len(routes[k]) and type(amount) is int and 1<=amount<=5000):
        raise ValueError("Invalid fare or ride")
    url=os.getenv("FARE_DATABASE_URL") if db is None else None
    if url:
        import psycopg
        conn=psycopg.connect(url,connect_timeout=5)
        marker='%s'
    else:
        conn=sqlite3.connect(db or 'pending.sqlite3')
        marker='?'
    with closing(conn):
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS fare_reports
                (record_id TEXT, board_seq INTEGER, exit_seq INTEGER, fare_pkr INTEGER,
                 reported_at TEXT, status TEXT DEFAULT 'pending')""")
            conn.execute('INSERT INTO fare_reports(record_id,board_seq,exit_seq,fare_pkr,reported_at) VALUES ('+
                         ','.join([marker]*5)+')',(k,i,j,amount,datetime.now(timezone.utc).isoformat()))
