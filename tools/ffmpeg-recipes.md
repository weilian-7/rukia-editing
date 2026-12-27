# FFmpeg 剪辑配方

我们自己验证过的命令思路。素材先认准角色（白发不等于露琪亚），真动漫视频片段优先，不拿图片动画冒充。

## 竖屏预览导出（手机能打开）

- 540x960，约 1-2MB，带声音轨，faststart（moov 在前）
- CRF 23 左右，30fps，GOP 60（2 秒）

```bash
ffmpeg -i in.mp4 -vf "scale=540:960:force_original_aspect_ratio=increase,crop=540:960" \
  -c:v libx264 -crf 23 -preset medium -g 60 -r 30 \
  -c:a aac -b:a 128k -movflags +faststart out.mp4
```

画面太满贴脸时：主体缩到约 76% 居中，四周用同画面压暗模糊做背景，加暗角和细白边，留呼吸感。

## 变速 Velocity

快进蓄力 -> 白闪卡点 -> 0.5x 慢放，慢放时裁切推镜放大特写。

- 分段 `setpts=PTS/速度`（如快进 2.0、慢放 0.5）
- 慢放段配合 crop 尺寸随时间缩小实现推镜
- 来源：Rajbharti06/Ultimate-Video-Editing-Skills 的 pro-effects 说明（只读说明，未运行其代码）

## 辉光 Glow / Bloom

画面分两层：一层高斯模糊，再 screen 混合叠回去，人物边缘发柔光。

```text
split[a][b];[b]gblur=sigma=20[blur];[a][blur]blend=all_mode=screen:all_opacity=0.15~0.2
```

## 白闪转场

`xfade=transition=fadewhite:duration=0.13` 对齐鼓点。转场要连续不突兀：叠化、蒙版、推镜、关键帧缓入缓出。

## RGB 故障爆发

只在鼓点那约 0.12 秒打开，平时画面干净：

```text
rgbashift=rh=6:bh=-6:enable='between(t,开始,结束)'
```

来源：dasein108/slope-studio 的 ffmpeg-recipes 说明（只读说明）。

## 节奏

- cut-to-beat：先定切点再分镜，切点对鼓点
- whip pan 甩镜约 4 帧
- emphasis zoom：8-12% punch-in 推镜强调
- 来源：Mas-AI-Official/daena 的 edit-choreography 说明（只读说明）

## 调色（冷感）

`colorbalance` 偏冷 + `eq` 微调 + `unsharp` 锐化 + `vignette` 暗角。色彩统一，人物是画面里最暗或最亮的一块。
