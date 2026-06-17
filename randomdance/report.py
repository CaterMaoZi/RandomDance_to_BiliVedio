# -*- coding: utf-8 -*-
"""
匹配结果按置信度分级，生成人工核对审核池 CSV

  >= READY_THRESHOLD        -> 可复核（几乎可确定）
  [NEEDS, READY)            -> 待复核（很可能正确）
  < NEEDS_REVIEW_THRESHOLD  -> 低置信（单独列出，多半需要换候选或放弃）
"""
import csv
import os
import sqlite3

try:
    import config
except ImportError:
    raise SystemExit("请先把 config.example.py 复制为 config.py 并填好配置")


def _fmt(sec):
    """把秒数格式化成 mm:ss.SSS，便于人工在视频里跳转核对。"""
    if sec is None:
        return ""
    m = int(sec // 60)
    return "%d:%06.3f" % (m, sec - m * 60)


def run():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # 每条音频只取置信度最高的一条匹配
    rows = c.execute("""
        SELECT m.*, af.file_name, af.song_name, af.segment_type,
               cp.video_title, cp.video_author
        FROM match_results m
        JOIN audio_files af ON m.audio_file_id = af.id
        LEFT JOIN candidate_pool cp
               ON cp.audio_file_id = m.audio_file_id
              AND cp.source_id = m.source_id
        WHERE m.id IN (SELECT id FROM match_results m2
                       WHERE m2.audio_file_id = m.audio_file_id
                       ORDER BY m2.confidence DESC LIMIT 1)
        ORDER BY m.confidence DESC""").fetchall()

    review, lowconf = [], []
    counts = {"ready": 0, "needs_review": 0, "low_confidence": 0}
    for r in rows:
        conf = r["confidence"]
        if conf >= config.READY_THRESHOLD:
            status = "ready"
        elif conf >= config.NEEDS_REVIEW_THRESHOLD:
            status = "needs_review"
        else:
            status = "low_confidence"
        counts[status] += 1
        rec = {
            "audio_file_id": r["audio_file_id"],
            "song": r["song_name"] or r["file_name"],
            "segment": r["segment_type"],
            "bvid": r["source_id"],
            "video_title": r["video_title"],
            "video_author": r["video_author"],
            "match_start": _fmt(r["match_start"]),
            "match_end": _fmt(r["match_end"]),
            "confidence": round(conf, 4),
            "status": status,
            "approve": "",   # 留空：人工核对后在此填 1 表示通过
        }
        (lowconf if status == "low_confidence" else review).append(rec)

    fields = ["audio_file_id", "song", "segment", "bvid", "video_title",
              "video_author", "match_start", "match_end", "confidence",
              "approve", "status"]

    def _write(path, recs):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for x in recs:
                w.writerow({k: x.get(k, "") for k in fields})

    _write("./reports/review.csv", review)
    _write("./reports/low_confidence.csv", lowconf)
    print("审核池已生成：可复核+待复核 %d 条 -> reports/review.csv，"
          "低置信 %d 条 -> reports/low_confidence.csv"
          % (len(review), len(lowconf)))
    print("分级统计：", counts)
    conn.close()


if __name__ == "__main__":
    run()
