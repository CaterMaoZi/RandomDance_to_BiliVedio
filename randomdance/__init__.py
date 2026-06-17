# -*- coding: utf-8 -*-
"""
RandomDance_to_BiliVedio —— 通用库 Music_to_BiliVedio 的规模化实例项目。

把成千上万个随舞（宅舞）音频片段，逐一在 Bilibili 上找到来源视频与精确时间段，
再按置信度分级生成可人工核对的审核池。

流水线各步骤：
  build_song_db  : 扫描音频目录、解析文件名、去重建立歌曲库
  search         : 按歌名分层搜索候选视频（含可信作者白名单加权）
  match_pipeline : 批量下载 + 指纹匹配（早停、断点续传）
  report         : 按置信度分级，生成审核池 CSV

底层的“下载 + 指纹匹配”能力来自 Music_to_BiliVedio。
"""
__version__ = "0.1.0"
