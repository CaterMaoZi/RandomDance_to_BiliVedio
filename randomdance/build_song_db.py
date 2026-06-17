# -*- coding: utf-8 -*-
"""
扫描音频目录，解析文件名，去重建立歌曲库。

假设每个音频文件名里通常已经带有“歌名 + 段落/时间”信息，例如：
  天真烂漫机能-32秒到1分31秒.mp3   -> 歌名=天真烂漫机能, 起=32s, 止=91s
  KING 副歌.mp3                     -> 歌名=KING, 段落=副歌

"""
import os
import re
import sqlite3

try:
    import config
except ImportError: 
    raise SystemExit("请先把 config.example.py 复制为 config.py 并填写路径")

SEGMENT_WORDS = {
    "副歌": "chorus", "高潮": "climax", "常用": "common",
    "开头": "intro", "结尾": "outro", "短片段": "short", "片段": "clip",
}

_CN = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
       "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def _cn_num(seg):
    """把一小段中文数字转成整数，支持“十”位（如 二十五 -> 25）。"""
    if not seg:
        return 0
    if seg.isdigit():
        return int(seg)
    if "十" in seg:
        a, _, b = seg.partition("十")
        return (_CN.get(a, 1) if a else 1) * 10 + (_CN.get(b, 0) if b else 0)
    v = 0
    for ch in seg:
        v = v * 10 + _CN.get(ch, 0)
    return v


def parse_time_token(text):
    """从“X分X秒 / X秒 / 一分十五秒”里解析出秒数；解析不出则返回 None。"""
    m = re.search(r"((?:\d+|[零一二两三四五六七八九十]+)分)?"
                  r"((?:\d+|[零一二两三四五六七八九十]+)秒?)?", text)
    if not m or not m.group(0).strip():
        return None
    mins = _cn_num(m.group(1)[:-1]) if m.group(1) else 0
    secs = _cn_num(re.sub(r"秒$", "", m.group(2))) if m.group(2) else 0
    total = mins * 60 + secs
    return total if (m.group(1) or m.group(2)) else None


def parse_filename(file_name):
    """把一个文件名解析成 (歌名, 段落标签, 起始秒, 结束秒)。

    规则是“尽量提取、提取不到就留空”，不强求每个文件都规整。
    """
    base = os.path.splitext(file_name)[0]
    segment = None
    for word, tag in SEGMENT_WORDS.items():
        if word in base:
            segment = tag
            base = base.replace(word, "")
            break
    ts = te = None
    rng = re.search(r"([\d零一二两三四五六七八九十分秒]+)\s*(?:到|-|~|—)\s*"
                    r"([\d零一二两三四五六七八九十分秒]+)", base)
    if rng:
        ts = parse_time_token(rng.group(1))
        te = parse_time_token(rng.group(2))
        base = base[:rng.start()] + base[rng.end():]
    song = re.sub(r"[-_·\s]+$", "", base).strip(" -_·")
    return song, segment, ts, te


def build(audio_dir, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS audio_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_name TEXT UNIQUE, file_path TEXT,
        song_name TEXT, segment_type TEXT,
        time_start REAL, time_end REAL,
        status TEXT DEFAULT 'pending')""")
    n = 0
    for fn in os.listdir(audio_dir):
        if not fn.lower().endswith(".mp3"):
            continue
        song, seg, ts, te = parse_filename(fn)
        try:
            conn.execute(
                "INSERT OR IGNORE INTO audio_files "
                "(file_name, file_path, song_name, segment_type, "
                "time_start, time_end) VALUES (?,?,?,?,?,?)",
                (fn, os.path.join(audio_dir, fn), song, seg, ts, te))
            n += 1
        except sqlite3.Error:
            pass
    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM audio_files").fetchone()[0]
    songs = conn.execute(
        "SELECT COUNT(DISTINCT song_name) FROM audio_files").fetchone()[0]
    conn.close()
    print("扫描完成：入库 %d 个音频，去重后约 %d 首歌" % (total, songs))


if __name__ == "__main__":
    build(config.AUDIO_DIR, config.DB_PATH)
