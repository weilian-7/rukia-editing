# Rukia Cut 小剪辑工具

我们自己写的工具：`tools/rukia_cut.py`，只用 Python 标准库 + 本机 ffmpeg/ffprobe，
不下载、不运行任何外部代码。先装好 ffmpeg 就能用，不用 pip 装任何东西。

## 三个命令

### 1. sheet — 取材先看清

抽一排带秒数的缩略图拼图，剪之前先认准角色、看构图和燃点在哪一秒，
避免白发小配角认成露琪亚、也避免画面贴满太挤。

```bash
python3 tools/rukia_cut.py sheet 素材.mp4 --every 1 --cols 5 -o sheet.jpg
```

### 2. vertical — 横屏完整放进竖屏

横屏素材一点不裁、不挤压地放进 540x960 竖屏中间，
上下是同画面压暗模糊的留白；响度标准化 -14 LUFS；
没音轨自动补静音轨；faststart，手机私信能直接打开。

```bash
python3 tools/rukia_cut.py vertical 素材.mp4 -o out.mp4
python3 tools/rukia_cut.py vertical 素材.mp4 -o out.mp4 --subject 0.8 --start 3 --duration 13
```

- `--subject` 主体宽度占比，1.0 铺满宽度，想更留白用 0.8
- `--start` / `--duration` 截片段（比如只取燃点那 13 秒）
- `--crf` 文件太大时调到 26 再压一版

### 3. qc — 发布前检查

时长、分辨率、音轨、平均/峰值音量、0.4 秒以上黑帧段，一眼看完。

```bash
python3 tools/rukia_cut.py qc out.mp4
```

## 已验证

2026-12-29 用一护实力版小样实测：sheet 抽帧拼图、vertical 主体 80% 导出
540x960（0.5MB/5 秒）、qc 报出时长/音量/无黑帧，三个命令都能跑通。
