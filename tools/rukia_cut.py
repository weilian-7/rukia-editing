#!/usr/bin/env python3
"""Rukia Cut — 我们自己的小剪辑工具（只用 Python 标准库 + 本机 ffmpeg/ffprobe）。

不下载、不运行任何外部代码。所有命令都以参数列表方式调用 ffmpeg，
不经过 shell，文件名里有空格或特殊字符也不会被当成命令执行。

用法示例：
  # 1) 取材：先抽一排缩略图，看清角色/构图/燃点再剪
  python3 tools/rukia_cut.py sheet 素材.mp4 --every 1 --cols 5 -o sheet.jpg

  # 2) 横屏完整放进竖屏（不裁切、不挤压），上下压暗模糊留白 + 配乐响度 -14 LUFS
  python3 tools/rukia_cut.py vertical 素材.mp4 -o out.mp4
  python3 tools/rukia_cut.py vertical 素材.mp4 -o out.mp4 --subject 0.8 --start 3 --duration 13

  # 3) 发布前 QC：时长/分辨率/音量/黑帧检查
  python3 tools/rukia_cut.py qc out.mp4

默认成片：540x960、30fps、H.264 CRF23、AAC 128k、faststart（手机能直接打开）。
"""

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path


def die(msg: str) -> "SystemExit":
    print(f"错误：{msg}", file=sys.stderr)
    return SystemExit(1)


def need(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise die(f"找不到 {tool}，请先安装 ffmpeg（它自带 ffprobe）。")
    return path


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd))
    return subprocess.run(cmd, check=False, text=True, capture_output=True)


def probe(src: Path) -> dict:
    ffprobe = need("ffprobe")
    cmd = [
        ffprobe, "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(src),
    ]
    r = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if r.returncode != 0:
        raise die(f"ffprobe 读不了 {src}：{r.stderr.strip()[-300:]}")
    return json.loads(r.stdout)


def check_input(src: Path) -> dict:
    if not src.is_file():
        raise die(f"输入文件不存在：{src}")
    info = probe(src)
    if not any(s.get("codec_type") == "video" for s in info.get("streams", [])):
        raise die(f"{src} 里没有视频轨。")
    return info


def cmd_sheet(args: argparse.Namespace) -> int:
    """抽帧拼图：取材前先看清每一秒画面，认准角色再下刀。"""
    ffmpeg = need("ffmpeg")
    src = Path(args.input)
    info = check_input(src)
    duration = float(info.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise die("读不到视频时长。")
    every = max(0.2, args.every)
    count = max(1, math.ceil(duration / every))
    rows = math.ceil(count / args.cols)
    out = Path(args.output)
    # fps=1/every 抽帧，缩到 270 宽，再 tile 拼成网格；drawtext 标秒数便于选切点。
    vf = (
        f"fps=1/{every},scale=270:-2,"
        f"drawtext=text='%{{eif\\:t*{every}\\:d}}s':x=6:y=6:fontsize=20:"
        f"fontcolor=white:borderw=2:bordercolor=black,"
        f"tile={args.cols}x{rows}:margin=4:padding=4"
    )
    cmd = [ffmpeg, "-y", "-i", str(src), "-vf", vf, "-frames:v", "1", str(out)]
    r = run(cmd)
    if r.returncode != 0 or not out.is_file():
        # drawtext 依赖字体时退回无文字版，工具本身不能因此罢工。
        vf_plain = f"fps=1/{every},scale=270:-2,tile={args.cols}x{rows}:margin=4:padding=4"
        r = run([ffmpeg, "-y", "-i", str(src), "-vf", vf_plain,
                 "-frames:v", "1", str(out)])
    if r.returncode != 0 or not out.is_file():
        print(r.stderr[-2000:], file=sys.stderr)
        raise die("抽帧拼图失败。")
    print(f"好了：{out}（约 {count} 帧，每 {every:g} 秒一帧）")
    return 0


def cmd_vertical(args: argparse.Namespace) -> int:
    """横屏素材完整放入 540x960 竖屏：主体不裁不挤，背景同画面压暗模糊留白。"""
    ffmpeg = need("ffmpeg")
    src = Path(args.input)
    info = check_input(src)
    has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    out = Path(args.output)
    if out.resolve() == src.resolve():
        raise die("输出不能和输入是同一个文件。")
    subject = min(1.0, max(0.4, args.subject))
    fg_w = int(540 * subject) // 2 * 2  # 偶数宽度，H.264 要求
    # 背景：放大铺满 540x960 -> 高斯模糊 -> 压暗；前景：等比缩到 fg_w 宽居中叠上。
    vf = (
        "[0:v]split=2[bg][fg];"
        "[bg]scale=540:960:force_original_aspect_ratio=increase,crop=540:960,"
        "gblur=sigma=28,eq=brightness=-0.18:saturation=0.75[bgb];"
        f"[fg]scale={fg_w}:-2[fgs];"
        "[bgb][fgs]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v]"
    )
    cmd = [ffmpeg, "-y"]
    if args.start > 0:
        cmd += ["-ss", str(args.start)]
    cmd += ["-i", str(src)]
    if args.duration > 0:
        cmd += ["-t", str(args.duration)]
    cmd += ["-filter_complex", vf, "-map", "[v]"]
    if has_audio:
        # loudnorm 一遍式标准化到 -14 LUFS（抖音常用响度），避免忽大忽小。
        cmd += ["-map", "0:a", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                "-c:a", "aac", "-b:a", "128k"]
    else:
        # 没声音轨也补一条静音轨：有些手机/平台没音轨会加载不出来。
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-map", "1:a", "-c:a", "aac", "-b:a", "64k", "-shortest"]
    cmd += ["-c:v", "libx264", "-crf", str(args.crf), "-preset", "medium",
            "-g", "60", "-movflags", "+faststart", str(out)]
    r = run(cmd)
    if r.returncode != 0 or not out.is_file():
        print(r.stderr[-2000:], file=sys.stderr)
        raise die("竖屏导出失败。")
    size_mb = out.stat().st_size / 1024 / 1024
    print(f"好了：{out}（540x960，主体宽 {subject:.0%}，{size_mb:.1f}MB，faststart）")
    if size_mb > 3:
        print("提示：文件偏大，私信预览建议 --crf 26 再压一版。")
    return 0


def cmd_qc(args: argparse.Namespace) -> int:
    """发布前检查：时长、分辨率、音轨、平均/峰值音量、黑帧。"""
    ffmpeg = need("ffmpeg")
    src = Path(args.input)
    info = check_input(src)
    fmt = info.get("format", {})
    video = next(s for s in info["streams"] if s.get("codec_type") == "video")
    audio = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    print(f"文件：{src}（{src.stat().st_size / 1024 / 1024:.1f}MB）")
    print(f"时长：{float(fmt.get('duration') or 0):.1f}s")
    print(f"画面：{video.get('width')}x{video.get('height')} {video.get('codec_name')}")
    print(f"声音：{'有 ' + str(audio.get('codec_name')) if audio else '没有音轨（建议补静音轨）'}")
    r = run([ffmpeg, "-i", str(src), "-af", "volumedetect",
             "-vf", "blackdetect=d=0.4:pix_th=0.10", "-f", "null", "-"])
    log = r.stderr
    for key in ("mean_volume", "max_volume"):
        for line in log.splitlines():
            if key in line:
                print(line.split("]")[-1].strip())
    blacks = [ln.split("]")[-1].strip() for ln in log.splitlines() if "black_start" in ln]
    print("黑帧段：" + ("；".join(blacks) if blacks else "无（0.4 秒以上）"))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Rukia Cut 小剪辑工具（取材拼图 / 竖屏留白导出 / QC）")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sheet", help="抽帧拼图，先看清素材再剪")
    s.add_argument("input")
    s.add_argument("-o", "--output", default="sheet.jpg")
    s.add_argument("--every", type=float, default=1.0, help="每几秒抽一帧（默认 1）")
    s.add_argument("--cols", type=int, default=5, help="每行几帧（默认 5）")
    s.set_defaults(fn=cmd_sheet)

    v = sub.add_parser("vertical", help="横屏完整放进竖屏，上下留白不挤")
    v.add_argument("input")
    v.add_argument("-o", "--output", default="out-vertical.mp4")
    v.add_argument("--subject", type=float, default=1.0,
                   help="主体宽度占比 0.4~1.0（默认 1.0 铺满宽度；想更留白用 0.8）")
    v.add_argument("--start", type=float, default=0.0, help="从第几秒开始")
    v.add_argument("--duration", type=float, default=0.0, help="截取几秒（0=全长）")
    v.add_argument("--crf", type=int, default=23, help="画质/体积（默认 23，越大文件越小）")
    v.set_defaults(fn=cmd_vertical)

    q = sub.add_parser("qc", help="发布前检查时长/音量/黑帧")
    q.add_argument("input")
    q.set_defaults(fn=cmd_qc)

    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
