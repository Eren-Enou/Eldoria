"""Versioned derived, immutable SQLite history index; never a world save.

Authoritative v1 checkpoints and notebook identities remain unchanged. Reads use
keyset pagination. Full verification is explicit rather than repeated per page.
"""
import os
from pathlib import Path
import sqlite3
import struct
from urllib.parse import quote
import zlib
import json

from campaign import canonical, sha
from analysis import variant

SCHEMA = "settlement-observation-index/v1"


def chain(previous, raw):
    return sha(previous.encode() + struct.pack("<Q", len(raw)) + raw)


def world_key(checkpoint):
    p = checkpoint["payload"]
    return sha(canonical([checkpoint["runtime"], p["state"]["config"], [a["id"] for a in p["characters"]], p["state"]["initial_food"]]))


def open_read(path):
    path = Path(path).resolve()
    assert not path.name.endswith(".pending") and path.is_file(), "incomplete or missing index"
    db = sqlite3.connect("file:" + quote(path.as_posix(), safe="/:") + "?mode=ro&immutable=1", uri=True)
    try:
        meta = dict(db.execute("select key,value from metadata"))
        assert meta["schema"] == SCHEMA
    except Exception:
        db.close()
        raise
    return db, meta


def build(checkpoint, path):
    path = Path(path)
    pending = path.with_name(path.name + ".pending")
    assert not path.exists() and not pending.exists(), "fresh index path required"
    fd = os.open(pending, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)
    db = sqlite3.connect(pending)
    try:
        db.executescript("create table metadata(key text primary key,value text not null); create table events(id integer primary key,tick integer,actor text,cause integer,kind text,outcome text,body blob,prefix text); create table subjects(actor text,id integer,primary key(actor,id)); create index subjects_by_id on subjects(id,actor); create index by_tick on events(tick,id); create index by_cause on events(cause,id); create index by_kind on events(kind,id);")
        previous = "eldoria-observer-prefix/v1"
        jobs = {}
        history = checkpoint["payload"]["state"]["history"]
        for r in history:
            raw = canonical(r)
            previous = chain(previous, raw)
            kind, v = variant(r["kind"])
            subjects = {r["actor"]}
            if kind == "Started":
                j = v["commitment"]
                jobs[j["id"]] = j
                subjects.update(j["participants"])
            if kind == "Finished":
                subjects.update(jobs[v["commitment"]]["participants"])
            if kind == "Refused":
                subjects.update(jobs[v["invitation"]]["participants"])
            outcome = v.get("outcome", v.get("reason"))
            db.execute("insert into events values(?,?,?,?,?,?,?,?)", (r["id"], r["tick"], str(r["actor"]), r["cause"], kind, outcome, zlib.compress(raw), previous))
            db.executemany("insert into subjects values(?,?)", [(str(i), r["id"]) for i in subjects if i is not None])
        meta = {"schema": SCHEMA, "runtime": checkpoint["runtime"], "rules": checkpoint["rules"], "payload_checksum": checkpoint["checksum"], "world": world_key(checkpoint), "records": str(len(history)), "terminal_prefix": previous}
        db.executemany("insert into metadata values(?,?)", meta.items())
        db.commit()
    finally:
        db.close()
    with pending.open("r+b") as stream:
        os.fsync(stream.fileno())
    # Publication is no-overwrite; crash leftovers are refused, never promoted.
    os.link(pending, path)
    pending.unlink()
    return meta


def page(path, after=-1, limit=30, actor=None, cause=None):
    assert -1 <= after and 1 <= limit <= 1000
    db, meta = open_read(path)
    try:
        sql = "select e.body,e.prefix from events e "
        if actor is not None:
            sql += "join subjects s on s.id=e.id "
        sql += "where e.id>? "
        values = [after]
        if actor is not None:
            sql += "and s.actor=? "; values.append(str(actor))
        if cause is not None:
            sql += "and e.cause=? "; values.append(cause)
        sql += "order by e.id limit ?"; values.append(limit)
        rows = []
        for data, prefix in db.execute(sql, values):
            raw = zlib.decompress(data)
            record = json.loads(raw)
            if actor is not None and variant(record["kind"])[0] == "Decision":
                assert record["actor"] == actor, "foreign private decision"
            rows.append({"record": record, "notebook_anchor": {"world": meta["world"], "record": record["id"], "tick": record["tick"], "prefix": prefix}})
        return {"schema": SCHEMA, "runtime": meta["runtime"], "rules": meta["rules"],
                "payload_checksum": meta["payload_checksum"], "perspective": "observer" if actor is None else "involved-actor historical projection, not current retained cognition", "rows": rows, "next_after": rows[-1]["record"]["id"] if rows else after, "world": meta["world"]}
    finally:
        db.close()


def verify(checkpoint, path):
    db, meta = open_read(path)
    try:
        assert db.execute("pragma integrity_check").fetchone()[0] == "ok"
        assert meta["runtime"] == checkpoint["runtime"] and meta["rules"] == checkpoint["rules"]
        assert meta["payload_checksum"] == checkpoint["checksum"] and meta["world"] == world_key(checkpoint)
        history = checkpoint["payload"]["state"]["history"]
        assert int(meta["records"]) == db.execute("select count(*) from events").fetchone()[0] == len(history)
        previous = "eldoria-observer-prefix/v1"
        jobs = {}
        for source, row in zip(history, db.execute("select id,tick,actor,cause,kind,outcome,body,prefix from events order by id"), strict=True):
            i, tick, actor, cause, kind, outcome, data, prefix = row
            raw = zlib.decompress(data)
            assert raw == canonical(source)
            previous = chain(previous, raw)
            k, v = variant(source["kind"])
            assert (i, tick, actor, cause, kind, outcome, prefix) == (source["id"], source["tick"], str(source["actor"]), source["cause"], k, v.get("outcome", v.get("reason")), previous)
            subjects = {source["actor"]}
            if k == "Started":
                jobs[v["commitment"]["id"]] = v["commitment"]
                subjects.update(v["commitment"]["participants"])
            elif k == "Finished":
                subjects.update(jobs[v["commitment"]]["participants"])
            elif k == "Refused":
                subjects.update(jobs[v["invitation"]]["participants"])
            actual = {int(x[0]) for x in db.execute("select actor from subjects where id=?", (i,))}
            assert actual == subjects - {None}
        assert previous == meta["terminal_prefix"]
        assert db.execute("select count(*) from subjects where id not in (select id from events)").fetchone()[0] == 0
        return {"records": len(history), "terminal_prefix": previous, "world": meta["world"], "canonical_history_exact": True, "notebook_prefix_algorithm": "unchanged eldoria-observer-prefix/v1"}
    finally:
        db.close()
