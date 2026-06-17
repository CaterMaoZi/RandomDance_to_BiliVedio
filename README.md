## RandomDance_to_BiliVedio

> 随舞（宅舞）音频自动溯源：把成千上万个随机舞蹈音频片段，逐一在 Bilibili 上找到来源视频与精确时间段，再统一汇总进人工审核池。

这是 [Music_to_BiliVedio](https://github.com/CaterMaoZi/Music_to_BiliVedio) 的一个**真实、规模化的实例项目**。
通用库 Music_to_BiliVedio 解决「给定一段音频 + 歌名，找到来源 B 站视频并精确定位时间段」这一核心能力；
本项目则展示如何把它用在一个上千条音频的真实任务里：批量建立本地指纹缓存、按歌名分层搜索候选、
并行下载、早停匹配，最后生成可人工核对的报告。

## 与 Music_to_BiliVedio 的关系

- **Music_to_BiliVedio**：底层通用库（指纹匹配 / 下载器 / 候选搜索）。
- **RandomDance_to_BiliVedio**（本项目）：在它之上加了一整套面向规模化的工程——
  歌曲库构建、分层候选搜索（可信作者白名单加权）、断点续传式批量匹配、置信度分级、审核池汇总。

只想要「找视频 + 定位片段」用 Music_to_BiliVedio 即可；想看它在真实项目里怎么接、怎么扛规模，读本项目。

## step总览

```
1. 扫描音频目录 -> 解析歌名/段落/时间 -> 去重建立歌曲库
2. 为每条本地音频建立指纹缓存（一次算好，反复复用）
3. 按歌名分层搜索候选视频：官方MV / 作者官方账号 / 知名搬运 -> 候选池
4. 逐候选下载音轨 -> 指纹匹配 -> 早停（置信度够高即停）
5. 置信度分级 -> 审核池
6. 人工核对审核池 -> 确认无误后再提交
```

## 设计原则

- **准确率优先于完成率**
- **时间轴只由本地信号算法确定**：片段在视频中的位置由音频指纹定位
- **礼貌、可续传**：下载限速、失败重试、断点续传，已完成的自动跳过

## 可选大模型辅助匹配

- **大模型兜底搜索（可选）：仅在常规搜索找不到足够候选时调用。**
- **在./randomdance/config.py 中 开启ENABLE_LLM_SEARCH = True**
- **需要则自行填入你的服务地址与密钥**

## 安装

```bash
pip install -r requirements.txt
# 另需系统安装 ffmpeg
# 并确保能导入 Music_to_BiliVedio 的 music_to_bili 包（装成包或加入 PYTHONPATH）
```

## 目录结构

| 路径 | 作用 |
|------|------|
| `randomdance/build_song_db.py` | 扫描音频目录、解析文件名、去重，建立歌曲库 |
| `randomdance/search.py` | 按歌名分层搜索候选视频（含可信作者白名单加权） |
| `randomdance/match_pipeline.py` | 批量下载 + 指纹匹配（早停、断点续传），写入匹配结果 |
| `randomdance/report.py` | 按置信度分级，生成审核池 CSV |
| `randomdance/config.example.py` | 配置模板（路径、阈值、可信账号等）；复制为 config.py 后填写 |


## License

Apache 2.0
