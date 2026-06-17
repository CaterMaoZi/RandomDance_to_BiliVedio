# -*- coding: utf-8 -*-
"""
一键运行脚本

依次执行：
  1. build_song_db —— 扫描音频目录、解析文件名、去重建库
  2. search        —— 按歌名分层搜索候选视频
  3. match_pipeline—— 逐候选下载音轨 + 指纹匹配（早停、断点续传）
  4. report        —— 按置信度分级，生成审核池 CSV

用法：
  1) 先把 randomdance/config.example.py 复制成 randomdance/config.py 并填好路径；
  2) 确保系统已装 ffmpeg，且能 import 到 Music_to_BiliVedio 的 music_to_bili 包；
  3) 直接运行：  python run_all.py

"""
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
# randomdance 各子模块用的是 bare `import config`，需把该包目录也加入搜索路径
sys.path.insert(0, os.path.join(_HERE, "randomdance"))


def _check_prereqs():
    cfg = os.path.join(os.path.dirname(__file__), "randomdance", "config.py")
    if not os.path.exists(cfg):
        raise SystemExit(
            "缺少 randomdance/config.py，请先把 config.example.py 复制为 "
            "config.py 并填好 AUDIO_DIR / DB_PATH 等路径")
    try:
        import music_to_bili
    except ImportError:
        raise SystemExit(
            "无法导入 music_to_bili（底层通用库 Music_to_BiliVedio）。\n"
            "请把它装成包，或把其仓库目录加入 PYTHONPATH 后再运行")


def _step(idx, title, func):
    print("\n" + "=" * 60)
    print("第 %d 步：%s" % (idx, title))
    print("=" * 60, flush=True)
    t0 = time.time()
    func()
    print("-- 第 %d 步完成，用时 %.1f 秒 --" % (idx, time.time() - t0))


def main():
    _check_prereqs()
    from randomdance import config
    from randomdance import build_song_db, search, match_pipeline, report

    _step(1, "扫描音频、建立歌曲库",
          lambda: build_song_db.build(config.AUDIO_DIR, config.DB_PATH))
    _step(2, "按歌名搜索候选视频", search.run)
    _step(3, "下载 + 指纹匹配", match_pipeline.run)
    _step(4, "生成审核池 CSV", report.run)

    print("\n全部完成。请到 reports/ 目录人工核对 review.csv，"
          "确认无误后再按你自己的接口提交。")


if __name__ == "__main__":
    main()
