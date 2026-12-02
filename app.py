"""
拼音巩固 · 后端
FastAPI + SQLite，单文件。
- 题库：./data/items.json（由 tools/build_items.py 生成；数据库为空时导入）
- 计划：./data/plan.json（每天标题）
- 记录：DB_PATH 指向的 SQLite 文件（容器内默认 /data/pinyin.db，挂载到宿主机 ./db）
- 前端：./static/index.html（自包含单页，带语音朗读）
"""
import csv
import io
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
ITEMS_FILE = BASE_DIR / "data" / "items.json"
PLAN_FILE = BASE_DIR / "data" / "plan.json"
DB_PATH = os.environ.get("DB_PATH", str(BASE_DIR / "db" / "pinyin.db"))
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
TZ = ZoneInfo(os.environ.get("TZ", "Asia/Shanghai"))

# 读音音频：优先挂载目录里的家长录音（db/audio/），其次用随仓库附带的（static/audio/）
AUDIO_USER = Path(DB_PATH).parent / "audio"
AUDIO_BUILTIN = STATIC_DIR / "audio"
AUDIO_EXTS = (".mp3", ".m4a", ".wav", ".ogg")


def audio_alias(group: str) -> str:
    """文件名只用 ASCII：ü 写作 v（üe → ve）。"""
    return group.replace("ü", "v")


def find_audio(group: str):
    alias = audio_alias(group)
    for folder in (AUDIO_USER, AUDIO_BUILTIN):
        for ext in AUDIO_EXTS:
            if (folder / f"{alias}{ext}").exists():
                return f"/audio/{alias}{ext}"
    return None

RESULT_LABELS = {0: "错", 1: "想一会", 2: "秒答"}
RESULT_KEYS = {0: "wrong", 1: "slow", 2: "ok"}
TARGET_GROUPS = ["ie", "üe", "er", "ye", "yue", "yuan", "yin", "yun", "ying"]
INITIALS = ["b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x",
            "zh", "ch", "sh", "r", "z", "c", "s", "y", "w"]
FINALS = ["a", "o", "e", "i", "u", "ü", "ai", "ei", "ui", "ao", "ou", "iu", "ie", "üe", "er",
          "an", "en", "in", "un", "ün", "ang", "eng", "ing", "ong"]
WHOLE = ["zhi", "chi", "shi", "ri", "zi", "ci", "si", "yi", "wu", "yu", "ye", "yue", "yuan", "yin", "yun", "ying"]
BASE_ORDER = INITIALS + FINALS + WHOLE

app = FastAPI(title="拼音巩固")


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS items (
                id      INTEGER PRIMARY KEY,
                day     INTEGER NOT NULL,
                "order" INTEGER NOT NULL,
                pinyin  TEXT NOT NULL,
                char    TEXT DEFAULT '',
                emoji   TEXT DEFAULT '',
                "group" TEXT NOT NULL,
                kind    TEXT NOT NULL DEFAULT 'base',
                speak   TEXT DEFAULT '',
                final   TEXT DEFAULT '',
                init    TEXT DEFAULT '',
                phase   TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS results (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id     INTEGER NOT NULL REFERENCES items(id),
                result      INTEGER NOT NULL CHECK (result IN (0, 1, 2)),
                note        TEXT DEFAULT '',
                recorded_at TEXT NOT NULL
            );
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        if count == 0:
            items = json.loads(ITEMS_FILE.read_text(encoding="utf-8"))
            conn.executemany(
                """
                INSERT INTO items (id, day, "order", pinyin, char, emoji, "group", kind, speak, final, init, phase)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                [
                    (
                        i["id"], i["day"], i["order"], i["pinyin"], i.get("char", ""), i.get("emoji", ""),
                        i["group"], i.get("kind", "base"), i.get("speak", ""), i.get("final", ""), i.get("init", ""),
                        i["phase"],
                    )
                    for i in items
                ],
            )


init_db()

PLAN_TITLES = {}
if PLAN_FILE.exists():
    try:
        PLAN_TITLES = {d["day"]: d["title"] for d in json.loads(PLAN_FILE.read_text(encoding="utf-8"))["days"]}
    except Exception:
        PLAN_TITLES = {}


class RecordIn(BaseModel):
    item_id: int
    result: int


class NoteIn(BaseModel):
    item_id: int
    note: str = ""


# 每个练习项 + 首次结果 / 最新结果 / 备注 / 尝试次数
ITEM_QUERY = """
SELECT i.id, i.day, i."order", i.pinyin, i.char, i.emoji, i."group" AS grp, i.kind, i.speak, i.phase,
       (SELECT result FROM results r WHERE r.item_id = i.id ORDER BY r.id LIMIT 1)      AS first_result,
       (SELECT result FROM results r WHERE r.item_id = i.id ORDER BY r.id DESC LIMIT 1) AS last_result,
       (SELECT note   FROM results r WHERE r.item_id = i.id ORDER BY r.id DESC LIMIT 1)  AS note,
       (SELECT COUNT(*) FROM results r WHERE r.item_id = i.id)                           AS attempts
FROM items i
"""


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.json")
def manifest():
    return FileResponse(STATIC_DIR / "manifest.json", media_type="application/manifest+json")


@app.get("/audio/{name}")
def audio(name: str):
    """读音文件：先找家长录音目录，再找仓库自带的。"""
    alias = Path(name).stem
    ext = Path(name).suffix.lower()
    if ext not in AUDIO_EXTS or not alias.isascii() or "/" in name or "\\" in name:
        raise HTTPException(404, "没有这个音频")
    for folder in (AUDIO_USER, AUDIO_BUILTIN):
        p = folder / f"{alias}{ext}"
        if p.exists():
            return FileResponse(p)
    raise HTTPException(404, "没有这个音频")


@app.get("/api/plan")
def plan():
    """整个计划：每天标题、总题数、已完成数、秒答/想一会/错。"""
    with db() as conn:
        rows = conn.execute(ITEM_QUERY + ' ORDER BY i.day, i."order"').fetchall()
    days = {}
    for r in rows:
        d = days.setdefault(r["day"], {"day": r["day"], "total": 0, "done": 0, "ok": 0, "slow": 0, "wrong": 0})
        d["total"] += 1
        if r["first_result"] is not None:
            d["done"] += 1
            d[RESULT_KEYS[r["first_result"]]] += 1
    out = []
    for d in days.values():
        d["rate"] = round(d["ok"] / d["done"] * 100) if d["done"] else None
        d["title"] = PLAN_TITLES.get(d["day"], "")
        out.append(d)
    return out


@app.get("/api/day/{day}")
def day(day: int):
    """某一天的全部练习项（含已有结果）。"""
    with db() as conn:
        rows = conn.execute(ITEM_QUERY + ' WHERE i.day = ? ORDER BY i."order"', (day,)).fetchall()
    if not rows:
        raise HTTPException(404, "没有这一天")
    out = []
    for r in rows:
        d = dict(r)
        d["audio"] = find_audio(d["grp"]) if d["kind"] == "base" else None
        out.append(d)
    return out


@app.post("/api/record")
def record(body: RecordIn):
    """记录一次结果。同一项重练会追加一条记录（保留首次与最新）。"""
    if body.result not in (0, 1, 2):
        raise HTTPException(400, "result 必须是 0(错)/1(想一会)/2(秒答)")
    with db() as conn:
        if not conn.execute("SELECT 1 FROM items WHERE id = ?", (body.item_id,)).fetchone():
            raise HTTPException(404, "没有这个练习项")
        cur = conn.execute(
            "INSERT INTO results (item_id, result, recorded_at) VALUES (?, ?, ?)",
            (body.item_id, body.result, datetime.now(TZ).isoformat(timespec="seconds")),
        )
        return {"ok": True, "result_id": cur.lastrowid}


@app.post("/api/note")
def note(body: NoteIn):
    """给某项最新一次结果补备注（读成什么 / 写成什么）。"""
    with db() as conn:
        cur = conn.execute(
            """
            UPDATE results SET note = ?
            WHERE item_id = ? AND id = (SELECT MAX(id) FROM results WHERE item_id = ?)
            """,
            (body.note.strip()[:200], body.item_id, body.item_id),
        )
        return {"ok": True, "updated": cur.rowcount}


@app.post("/api/reset")
def reset():
    with db() as conn:
        conn.execute("DELETE FROM results")
    return {"ok": True}


@app.get("/api/stats")
def stats():
    """供统计页使用：每日汇总、按项目汇总（含基础项最近一次结果）、热力图数据、错题。"""
    with db() as conn:
        rows = [dict(r) for r in conn.execute(ITEM_QUERY + ' ORDER BY i.day, i."order"').fetchall()]

    days, groups = {}, {}
    for r in rows:
        d = days.setdefault(r["day"], {"day": r["day"], "total": 0, "done": 0, "ok": 0, "slow": 0, "wrong": 0})
        d["total"] += 1
        g = groups.setdefault(r["grp"], {
            "group": r["grp"], "total": 0, "done": 0, "ok": 0,
            "by_day": {}, "errors": [], "speak": "", "audio": None, "kind": "word",
            "latest_base": None, "latest_base_day": None,
        })
        g["total"] += 1
        if r["kind"] == "base":
            g["kind"] = "base"
            g["speak"] = r["speak"]
            g["audio"] = find_audio(r["grp"])
            if r["first_result"] is not None and (g["latest_base_day"] is None or r["day"] >= g["latest_base_day"]):
                g["latest_base"], g["latest_base_day"] = r["first_result"], r["day"]
        if r["first_result"] is None:
            continue
        d["done"] += 1
        d[RESULT_KEYS[r["first_result"]]] += 1
        g["done"] += 1
        g["ok"] += r["first_result"] == 2
        # 当天该项目取"最差"结果，用于热力图
        g["by_day"][r["day"]] = min(g["by_day"].get(r["day"], 2), r["first_result"])
        if r["first_result"] == 0 or r["last_result"] == 0:
            g["errors"].append({
                "pinyin": r["pinyin"], "char": r["char"], "day": r["day"],
                "first": r["first_result"], "last": r["last_result"],
                "note": r["note"] or "", "attempts": r["attempts"],
            })

    day_list = []
    for d in sorted(days.values(), key=lambda x: x["day"]):
        d["rate"] = round(d["ok"] / d["done"] * 100) if d["done"] else None
        day_list.append(d)

    group_list = []
    for g in groups.values():
        g["rate"] = round(g["ok"] / g["done"] * 100) if g["done"] else None
        # 连续全对天数（从最近一次有记录的 day 往前数）
        streak = 0
        for day in sorted(g["by_day"], reverse=True):
            if g["by_day"][day] == 2:
                streak += 1
            else:
                break
        g["streak"] = streak
        g["last_day"] = max(g["by_day"]) if g["by_day"] else None
        # 最近 3 个有记录的 day 的题级秒答率
        recent_days = sorted(g["by_day"])[-3:]
        recent = [r for r in rows if r["grp"] == g["group"] and r["day"] in recent_days and r["first_result"] is not None]
        g["recent_rate"] = round(sum(1 for r in recent if r["first_result"] == 2) / len(recent) * 100) if recent else None
        group_list.append(g)

    def sort_key(g):
        if g["group"] in BASE_ORDER:
            return (0, BASE_ORDER.index(g["group"]))
        return (1, g["group"])

    group_list.sort(key=sort_key)
    return {
        "days": day_list,
        "groups": group_list,
        "catalog": {"initials": INITIALS, "finals": FINALS, "whole": WHOLE, "targets": TARGET_GROUPS},
    }


@app.get("/api/export.csv")
def export_csv():
    """导出全部记录为 CSV（带 BOM，Excel 直接打开不乱码）。"""
    with db() as conn:
        rows = conn.execute(
            """
            SELECT i.day, i."order", i.pinyin, i.char, i."group" AS grp, i.kind, i.phase,
                   r.result, r.note, r.recorded_at
            FROM results r JOIN items i ON i.id = r.item_id
            ORDER BY i.day, i."order", r.id
            """
        ).fetchall()
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf)
    w.writerow(["天", "序号", "拼音", "字", "分组", "类型", "阶段", "结果", "备注", "记录时间"])
    for r in rows:
        w.writerow([
            r["day"], r["order"], r["pinyin"], r["char"], r["grp"],
            "基础" if r["kind"] == "base" else "词", r["phase"],
            RESULT_LABELS[r["result"]], r["note"], r["recorded_at"],
        ])
    return PlainTextResponse(
        buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="pinyin-records.csv"'},
    )
