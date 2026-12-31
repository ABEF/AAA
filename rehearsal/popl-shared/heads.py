"""Append confirmed eventless blocks in a private SQLite fixture. Never change old timestamps."""
import sqlite3
import time


def advance(lab, *, state=None, logs=()):
    h=lab.history
    if not hasattr(h,'appended'):
        original=h.timestamp
        h.appended={}
        h.timestamp=lambda n: h.appended[n] if n in h.appended else original(n)
    with lab.lock:
        n=lab.rpc.safe+1
        stamp=int(time.time())
        if not (100<=n<=110 and h.timestamp(n-1)<stamp<h.timestamp(43)+86400):
            raise ValueError('Invalid new head')
        row=(*h._header(n)[:-1],stamp)
        db=sqlite3.connect(h.path.resolve(strict=True).as_uri()+'?mode=rw',uri=True)
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                if (db.execute('SELECT next_block FROM cursors WHERE chain=?',(row[0],)).fetchone()!=(n,) or
                        db.execute('SELECT * FROM blocks WHERE chain=? AND number=?',(row[0],n-1)).fetchone()!=h._header(n-1)):
                    raise ValueError('Lost synthetic history continuity')
                db.execute('INSERT INTO blocks VALUES(?,?,?,?,?)',row)
                db.executemany('INSERT INTO logs VALUES(?,?,?,?,?,?,?,?,?)',logs)
                db.execute('UPDATE cursors SET next_block=? WHERE chain=?',(n+1,row[0]))
        finally:
            db.close()
        h.appended[n]=stamp
        lab.rpc.states[h.hash(n)]=lab.rpc.states[h.hash(n-1)] if state is None else state
        lab.rpc.safe=n
    return n
