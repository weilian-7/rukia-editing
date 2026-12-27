# 响度与发布前 QC

思路来自 genchebur90-debug/video-editor-skill 的说明（只读说明，未运行其脚本；用我们自己的 ffmpeg 命令验证）。

## 响度标准化

EBU R128 loudnorm 到 -14 LUFS、真峰值 -1.5 dB 左右（抖音响度）：

```bash
ffmpeg -i in.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:v copy out.mp4
```

验证过：平均音量约 -16.2 dB、峰值 -1.4 dB，不爆音、不忽大忽小。

## 发布前检查清单

- [ ] 无黑帧：`blackdetect` 扫一遍
- [ ] 音量：`volumedetect` 看 mean / max，峰值不爆
- [ ] faststart：moov 在文件头，手机能直接加载
- [ ] 尺寸与体积：540x960、约 1-2MB、带声音轨
- [ ] 构图抽帧核对：主体不贴脸、不串标题卡、角色没认错
- [ ] 主题明确：一条只讲一件事/一个人
- [ ] 配乐卡点：切点对鼓点，爆发处最重
- [ ] 无多余字幕；预览先给用户看，点头才发布

## 工具评价（下载试用，只读说明）

- genchebur90-debug/video-editor-skill：纯 Python 无依赖，beat-sync + 调色 + 响度 + QC，最适合我们
- kajisho5/ffmpeg-skill：42 个工具功能最全，但较重
- inyogeshwar/reel-studio：绑 Antigravity、需装约 2GB 模型，不适合当前环境
- Concat（抖音清单里看到）：一句话驱动剪辑/字幕/封面，待了解

注意：外部仓库代码未直接运行；要运行需用户明确同意并先审查。
