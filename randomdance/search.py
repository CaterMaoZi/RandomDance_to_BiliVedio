# -*- coding: utf-8 -*-
"""
按歌名为每条待处理音频分层搜索候选视频，写入候选池

分层：
  1) 可信作者白名单：标题/作者命中 config.TRUSTED_AUTHORS 的额外加分；
  2) 官方 MV / 带歌手名的精确搜索；
  3) 普通歌名搜索兜底。
"""
import os
import sqlite3
import sys

try:
    import config
except ImportError:
    raise SystemExit("请先把 config.example.py 复制为 config.py 并填好配置")

# 复用通用库的搜索能力（假设 Music_to_BiliVedio 已安装或在 PYTHONPATH 中）
from music_to_bili import bili_search


def score_candidate(cand, song_name):
    """给一个候选打一个粗略的可信度分（越大越可能是正确来源）。

    评分只用标题/作者/播放量等公开元数据，纯启发式：
    - 标题完整包含歌名：大加分
    - 作者命中可信白名单：大加分
    - 播放量越高略微加分
    """
    title = (cand.get("title") or "")
    author = (cand.get("author") or "")
    score = 0
    if song_name and song_name in title:
        score += 35
    if any(t and t.lower() in author.lower() for t in config.TRUSTED_AUTHORS):
        score += 40
    elif any(t and t.lower() in title.lower() for t in config.TRUSTED_AUTHORS):
        score += 20
    play = cand.get("play", 0) or 0
    if play > 100000:
        score += 10
    elif play > 10000:
        score += 5
    return score


def ensure_table(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS candidate_pool (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        audio_file_id INTEGER, source_id TEXT,
        video_title TEXT, video_author TEXT,
        search_score REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(audio_file_id, source_id))""")
    conn.commit()


def run():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    ensure_table(conn)
    c = conn.cursor()
    done = set(r[0] for r in c.execute(
        "SELECT DISTINCT audio_file_id FROM candidate_pool"))
    rows = c.execute("SELECT id, song_name FROM audio_files "
                     "WHERE status='pending' ORDER BY id").fetchall()
    todo = [r for r in rows if r["id"] not in done and r["song_name"]]
    print("待搜索音频：%d 条" % len(todo))

    session = bili_search.new_session()
    for idx, r in enumerate(todo):
        afid, song = r["id"], r["song_name"]
        cands = bili_search.search_candidates(
            session, song, limit=config.MAX_CANDIDATES_PER_SONG)
        # 按可信度分从高到低排序，最多保留 MAX_CANDIDATES_PER_SONG 个
        scored = sorted(
            ({**cand, "score": score_candidate(cand, song)} for cand in cands),
            key=lambda x: x["score"], reverse=True)
        for cand in scored[:config.MAX_CANDIDATES_PER_SONG]:
            try:
                c.execute(
                    "INSERT OR IGNORE INTO candidate_pool "
                    "(audio_file_id, source_id, video_title, video_author, "
                    "search_score) VALUES (?,?,?,?,?)",
                    (afid, cand["bvid"], (cand.get("title") or "")[:200],
                     (cand.get("author") or "")[:50], cand["score"]))
            except sqlite3.Error:
                pass
        conn.commit()
        if (idx + 1) % 50 == 0:
            print("进度：%d/%d" % (idx + 1, len(todo)))

    total = c.execute("SELECT COUNT(*) FROM candidate_pool").fetchone()[0]
    covered = c.execute(
        "SELECT COUNT(DISTINCT audio_file_id) FROM candidate_pool").fetchone()[0]
    print("搜索完成：候选 %d 条，覆盖 %d 条音频" % (total, covered))
    conn.close()


if __name__ == "__main__":
    run()
