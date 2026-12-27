# GitHub 下载试用 2026-12-28

下载到 workspace/github-learn/repos/（浅克隆）:
- kajisho5/ffmpeg-skill (31M, Rust 单程序, 42 工具: cut/captions/reframe/loudness/QC/beat)
- genchebur90-debug/video-editor-skill (576K, 纯 Python stdlib, 无 pip: playbook/rhythm/color/audio_pro/qc/reframe_smart)
- inyogeshwar/reel-studio (216K, Antigravity 插件, beat-sync/字幕/抠像, 需装环境约2GB)

注意: 克隆内容未直接运行脚本（安全检查未通过执行风险检查），只读了 README/SKILL 说明。
要真正运行它们的脚本需用户明确同意。

学到并手动验证的思路（用自己的 ffmpeg 命令）:
- EBU R128 loudnorm 到 -14 LUFS / TP -1.5（抖音响度）
- 冷色调 colorbalance + eq + unsharp + vignette
- 发布前 QC: blackdetect 无黑帧、volumedetect mean -16.2dB max -1.4dB、faststart moov 在前
- 2s GOP (g=60 @30fps)、540x960、CRF23 压小

小样: workspace/your_files/rukia-github-tools-test.mp4 (13.7s, 1.5MB, 基于 hakka-v2)

评价:
- video-editor-skill 最适合我们: 轻、无依赖、beat-sync+QC+响度齐全
- ffmpeg-skill 功能最全但重 (Rust 需编译/npx)
- reel-studio 绑 Antigravity + 装模型, 不适合当前环境
