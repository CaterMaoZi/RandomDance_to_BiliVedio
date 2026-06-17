# -*- coding: utf-8 -*-
"""
对候选池逐条下载音轨、指纹匹配，写入匹配结果

下载与匹配都复用通用库 Music_to_BiliVedio
"""
import os
import sqlite3

try:
    import config
except ImportError:
    raise SystemExit("请先把 config.example.py 复制为 config.py 并填好配置")

from music_to_bili import downloader
from music_to_bili import fingerprint_matcher as fm


def ensure_table(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS match_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        audio_file_id INTEGER, source_id TEXT,
        match_start REAL, match_end REAL, confidence REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(audio_file_id, source_id))""")
    conn.commit()


def _video_pack(session, bvid):
    """取某个 BV 的指纹包：有缓存直接读，没有就下载音轨后构建并缓存。

    返回指纹包；视频已失效或下载失败则返回 None。
    """
    fp_path = os.path.join(config.FP_VIDEO_DIR, bvid + ".npz")
    if os.path.exists(fp_path):
        return fm.load_pack(fp_path)
    wav = os.path.join(config.TMP_WAV_DIR, bvid + ".wav")
    try:
        downloader.download_bv_audio(session, bvid, wav)
        pack = fm.build_pack(fm.load_audio(wav))
        fm.save_pack(fp_path, pack)
        return pack
    except downloader.DownloadError:
        return None
    finally:
        if os.path.exists(wav):
            os.remove(wav)


def _local_pack(audio_file_id, file_path, cache):
    """取某条本地音频的指纹包，进程内做一个小缓存避免重复计算。"""
    if audio_file_id not in cache:
        # 缓存别无限膨胀
        if len(cache) > 200:
            cache.clear()
        fp_path = os.path.join(config.FP_LOCAL_DIR, "%d.npz" % audio_file_id)
        if os.path.exists(fp_path):
            cache[audio_file_id] = fm.load_pack(fp_path)
        else:
            pack = fm.build_pack(fm.load_audio(file_path))
            os.makedirs(config.FP_LOCAL_DIR, exist_ok=True)
            fm.save_pack(fp_path, pack)
            cache[audio_file_id] = pack
    return cache[audio_file_id]


def run():
    import time
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    ensure_table(conn)
    c = conn.cursor()

    # 组织每条音频的候选列表（按搜索分从高到低）
    work = {}
    for r in c.execute("SELECT id, file_path FROM audio_files "
                       "WHERE status='pending'"):
        if os.path.exists(r["file_path"]):
            work[r["id"]] = {"path": r["file_path"], "cands": []}
    for r in c.execute("SELECT audio_file_id, source_id FROM candidate_pool "
                       "ORDER BY audio_file_id, search_score DESC, id"):
        if r["audio_file_id"] in work:
            cands = work[r["audio_file_id"]]["cands"]
            if len(cands) < config.MAX_CANDIDATES_PER_SONG:
                cands.append(r["source_id"])

    # 已处理过的组合 + 已解决的音频（用于断点续传与早停）
    tried = set(tuple(x) for x in c.execute(
        "SELECT audio_file_id, source_id FROM match_results"))
    resolved = dict(c.execute(
        "SELECT audio_file_id, MAX(confidence) FROM match_results "
        "GROUP BY audio_file_id"))

    session = downloader.new_session()
    local_cache = {}
    done = 0
    for afid, info in work.items():
        if resolved.get(afid, 0.0) >= config.RESOLVE_THRESHOLD:
            continue
        for bvid in info["cands"]:
            if (afid, bvid) in tried:
                continue
            vpack = _video_pack(session, bvid)
            time.sleep(config.DOWNLOAD_DELAY_SEC)   # 限速
            if vpack is None:
                continue
            r = fm.match_packs(_local_pack(afid, info["path"], local_cache), vpack)
            if r is None:
                continue
            c.execute("INSERT OR IGNORE INTO match_results "
                      "(audio_file_id, source_id, match_start, match_end, "
                      "confidence) VALUES (?,?,?,?,?)",
                      (afid, bvid, r["match_start"], r["match_end"],
                       r["confidence"]))
            conn.commit()
            tried.add((afid, bvid))
            if r["confidence"] > resolved.get(afid, 0.0):
                resolved[afid] = r["confidence"]
            # 早停：已经足够可信，不再试这条音频的其它候选
            if r["confidence"] >= config.RESOLVE_THRESHOLD:
                break
        done += 1
        if done % 50 == 0:
            print("已处理 %d 条音频" % done)

    total = c.execute("SELECT COUNT(*) FROM match_results").fetchone()[0]
    ok = c.execute("SELECT COUNT(*) FROM (SELECT audio_file_id FROM "
                   "match_results GROUP BY audio_file_id HAVING "
                   "MAX(confidence)>=?)", (config.RESOLVE_THRESHOLD,)).fetchone()[0]
    print("匹配完成：结果 %d 条，达到阈值的音频 %d 条" % (total, ok))
    conn.close()


if __name__ == "__main__":
    run()
