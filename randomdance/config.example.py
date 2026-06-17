# -*- coding: utf-8 -*-
"""
配置模板。请复制为 config.py 后按需填写；config.py

"""
import os

# 仓库根目录（本文件所在目录的上一级）
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 本地 SQLite 数据库路径：存放歌曲库、候选池、匹配结果等 首次 sqlite3.connect 会自动创建该文件
DB_PATH = os.path.join(_ROOT, "workspace", "database.sqlite")
# 绝对路径填写示例：
# DB_PATH = r"./workspace/database.sqlite"

# 随舞音频所在目录（只读使用，程序不会修改其中文件）
AUDIO_DIR = os.path.join(_ROOT, "audio")

# AUDIO_DIR = r"./audio"

# 各类缓存目录
FP_LOCAL_DIR = os.path.join(_ROOT, "workspace", "cache", "fp", "local")
FP_VIDEO_DIR = os.path.join(_ROOT, "workspace", "cache", "fp", "video")
TMP_WAV_DIR = os.path.join(_ROOT, "workspace", "cache", "video_audio")

# FP_LOCAL_DIR = r"./workspace/cache/fp/local"     # 本地音频指纹缓存
# FP_VIDEO_DIR = r"./workspace/cache/fp/video"     # 视频音轨指纹缓存
# TMP_WAV_DIR = r"./workspace/cache/video_audio"   # 下载音轨的临时目录

# 置信度阈值（可按自己的数据自行标定）
RESOLVE_THRESHOLD = 0.90    # 达到即认为某条音频已匹配成功，停止再试候选
READY_THRESHOLD = 0.98      # >=此值进入“可复核”等级
NEEDS_REVIEW_THRESHOLD = 0.85  # [0.85, 0.98) 进入“待复核”等级；更低则低置信

# 下载礼貌限速与并发
N_DOWNLOAD_WORKERS = 1      # 下载线程数；遇到风控可保持为 1
DOWNLOAD_DELAY_SEC = 1.5    # 每次下载之间的间隔秒数
MAX_CANDIDATES_PER_SONG = 6 # 每首歌最多尝试多少个候选视频

# 可信作者白名单：命中这些 UP 主名的候选视频额外加分
# （示例为占位，请替换成你场景里真正可信的官方/搬运账号）
TRUSTED_AUTHORS = [
    "Project_SEKAI资讯站",
    "DECO27_Official",
    # "阿赫official",
]

# 大模型兜底搜索（可选）：仅在常规搜索找不到足够候选时调用。
# 不需要就保持 ENABLE_LLM_SEARCH = False；需要则自行填入你的服务地址与密钥，
ENABLE_LLM_SEARCH = False
LLM_API_BASE = ""          # 例如某个 OpenAI 兼容接口地址
LLM_API_KEY = ""           # 你自己的apieky
LLM_MODEL = ""             # 模型名
