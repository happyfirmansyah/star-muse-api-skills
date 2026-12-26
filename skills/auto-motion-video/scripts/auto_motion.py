#!/usr/bin/env python3
"""Auto Motion Video — pipeline orisinal workspace ini.

Video mentah masuk -> pilih preset style -> video 9:16 (1080x1920) dengan
motion kamera terjadwal (zoom/pan/shake/punch), subtitle karaoke/efek teks,
sisipan B-roll dari folder, sound effect hasil sintesis sendiri
(whoosh/pop/ding/thump), dan ducking backsound.

Semua preset, nama gaya, dan kode di sini buatan sendiri. Tidak menyalin
aset, kode, atau nama style produk pihak mana pun.

Contoh:
  python3 auto_motion.py --input mentah.mp4 --style energi-kuning \
      --title "Judul hook" --captions teks.txt --output hasil.mp4
  python3 auto_motion.py --list-styles
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import wave
import struct

FPS = 30
W, H = 1080, 1920
SR = 48000
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

# ----------------------------------------------------------------------------
# Preset style orisinal. Warna ASS format &HAABBGGRR (alpha, blue, green, red).
# ----------------------------------------------------------------------------
PRESETS = {
    "energi-kuning": dict(
        desc="Karaoke kuning besar, punch zoom + shake tiap beat. Buat hook/viral.",
        grade="eq=saturation=1.25:contrast=1.08:brightness=0.02",
        frame=None,
        font="DejaVu Sans", size=76, bold=1, upper=True,
        primary="&H0000F2FF", secondary="&H00FFFFFF", outline="&H00000000",
        outline_w=7, shadow=3, margin_v=430, border_style=1, back="&H80000000",
        title_color="white", title_box="black@0.55", title_font=FONT_BOLD,
        zoom_amp=0.07, zoom_period=4.0, punch_amp=0.055, beat=2.0,
        shake=5.0, pan=14.0, sfx="pop", pop_text=True,
    ),
    "sinema-gelap": dict(
        desc="Sinematik gelap, zoom lambat, serif putih elegan. Buat cerita/misteri.",
        grade="eq=saturation=0.82:contrast=1.14:brightness=-0.04,vignette=PI/4.2",
        frame="drawbox=x=0:y=0:w=iw:h=110:color=black@0.85:t=fill,"
              "drawbox=x=0:y=ih-110:w=iw:h=110:color=black@0.85:t=fill",
        font="DejaVu Serif", size=58, bold=1, upper=False,
        primary="&H00E8E8E8", secondary="&H009A9A9A", outline="&H00000000",
        outline_w=4, shadow=2, margin_v=300, border_style=1, back="&H80000000",
        title_color="white", title_box="black@0.45", title_font=FONT_SERIF,
        zoom_amp=0.05, zoom_period=9.0, punch_amp=0.0, beat=4.0,
        shake=0.0, pan=10.0, sfx="whoosh", pop_text=False,
    ),
    "neon-malam": dict(
        desc="Neon cyan-magenta, teks menyala, zoom cepat. Buat musik/gaming/night vibe.",
        grade="eq=saturation=1.45:contrast=1.12,hue=h=6",
        frame="drawbox=x=18:y=18:w=iw-36:h=ih-36:color=0x00E5FF@0.85:t=5",
        font="DejaVu Sans", size=72, bold=1, upper=True,
        primary="&H00FFE500", secondary="&H00FF3DF2", outline="&H00201040",
        outline_w=6, shadow=6, margin_v=430, border_style=1, back="&H80000000",
        title_color="0x00E5FF", title_box="black@0.6", title_font=FONT_BOLD,
        zoom_amp=0.09, zoom_period=3.0, punch_amp=0.07, beat=1.5,
        shake=6.0, pan=16.0, sfx="ding", pop_text=True,
    ),
    "kertas-krem": dict(
        desc="Bingkai kertas krem, serif cokelat, gerak lembut. Buat edukasi/refleksi.",
        grade="eq=saturation=0.92:contrast=1.02:brightness=0.03,colorbalance=rs=0.06:bs=-0.06",
        frame="drawbox=x=0:y=0:w=iw:h=64:color=0xF3E9D2@1:t=fill,"
              "drawbox=x=0:y=ih-64:w=iw:h=64:color=0xF3E9D2@1:t=fill,"
              "drawbox=x=0:y=0:w=64:h=ih:color=0xF3E9D2@1:t=fill,"
              "drawbox=x=iw-64:y=0:w=64:h=ih:color=0xF3E9D2@1:t=fill",
        font="DejaVu Serif", size=60, bold=1, upper=False,
        primary="&H001E3A5F", secondary="&H006B4A2F", outline="&H00F3E9D2",
        outline_w=5, shadow=0, margin_v=330, border_style=1, back="&H00F3E9D2",
        title_color="0x3A2A18", title_box="0xF3E9D2@0.9", title_font=FONT_SERIF,
        zoom_amp=0.035, zoom_period=8.0, punch_amp=0.0, beat=4.0,
        shake=0.0, pan=18.0, sfx="whoosh", pop_text=False,
    ),
    "berita-cepat": dict(
        desc="Lower-third merah-putih ala breaking news. Buat fakta/info cepat.",
        grade="eq=saturation=1.1:contrast=1.06",
        frame="drawbox=x=0:y=ih-470:w=iw:h=210:color=0xC8102E@0.92:t=fill,"
              "drawbox=x=0:y=ih-470:w=iw:h=10:color=white@0.95:t=fill",
        font="DejaVu Sans", size=62, bold=1, upper=False,
        primary="&H0000F2FF", secondary="&H00FFFFFF", outline="&H00000000",
        outline_w=3, shadow=1, margin_v=300, border_style=1, back="&H80000000",
        title_color="white", title_box="0xC8102E@0.92", title_font=FONT_BOLD,
        zoom_amp=0.045, zoom_period=5.0, punch_amp=0.04, beat=2.5,
        shake=2.5, pan=10.0, sfx="thump", pop_text=False,
    ),
    "pastel-lembut": dict(
        desc="Pastel pink-biru, teks lembut membulat. Buat lifestyle/anak/heartwarming.",
        grade="eq=saturation=1.05:contrast=0.98:brightness=0.05,colorbalance=rs=0.05:bs=0.05",
        frame="drawbox=x=22:y=22:w=iw-44:h=ih-44:color=0xFFD1E8@0.9:t=8",
        font="DejaVu Sans", size=66, bold=1, upper=False,
        primary="&H00B84A8F", secondary="&H00FFFFFF", outline="&H00FFD1E8",
        outline_w=8, shadow=2, margin_v=430, border_style=1, back="&H80FFD1E8",
        title_color="0x8F2A63", title_box="white@0.75", title_font=FONT_BOLD,
        zoom_amp=0.04, zoom_period=6.0, punch_amp=0.03, beat=3.0,
        shake=0.0, pan=12.0, sfx="ding", pop_text=True,
    ),
    "komik-pop": dict(
        desc="Bingkai komik tebal, teks pop membesar. Buat lucu/reaksi/ranking.",
        grade="eq=saturation=1.35:contrast=1.12",
        frame="drawbox=x=0:y=0:w=iw:h=26:color=black@1:t=fill,"
              "drawbox=x=0:y=ih-26:w=iw:h=26:color=black@1:t=fill,"
              "drawbox=x=0:y=0:w=26:h=ih:color=black@1:t=fill,"
              "drawbox=x=iw-26:y=0:w=26:h=ih:color=black@1:t=fill,"
              "drawbox=x=40:y=40:w=iw-80:h=ih-80:color=white@0.9:t=4",
        font="DejaVu Sans", size=80, bold=1, upper=True,
        primary="&H0000F2FF", secondary="&H00FFFFFF", outline="&H00000000",
        outline_w=9, shadow=5, margin_v=450, border_style=1, back="&H80000000",
        title_color="black", title_box="0xFFD400@0.95", title_font=FONT_BOLD,
        zoom_amp=0.06, zoom_period=3.5, punch_amp=0.08, beat=1.8,
        shake=7.0, pan=12.0, sfx="pop", pop_text=True,
    ),
    "minimal-bersih": dict(
        desc="Minimalis putih kecil di bawah, gerak sangat halus. Buat brand/profesional.",
        grade="eq=saturation=1.02:contrast=1.03",
        frame=None,
        font="DejaVu Sans", size=50, bold=0, upper=False,
        primary="&H00FFFFFF", secondary="&H00BFBFBF", outline="&H00000000",
        outline_w=3, shadow=1, margin_v=260, border_style=3, back="&HA0000000",
        title_color="white", title_box="black@0.4", title_font=FONT_BOLD,
        zoom_amp=0.03, zoom_period=10.0, punch_amp=0.0, beat=5.0,
        shake=0.0, pan=8.0, sfx="whoosh", pop_text=False,
    ),
    "retro-vhs": dict(
        desc="Noise VHS, warna pudar, teks monospace. Buat nostalgia/throwback.",
        grade="eq=saturation=0.75:contrast=1.05:brightness=0.02,noise=alls=14:allf=t+u,"
              "chromashift=cbh=4:crh=-4",
        frame="drawbox=x=0:y=54:w=iw:h=6:color=white@0.35:t=fill,"
              "drawbox=x=0:y=ih-60:w=iw:h=6:color=white@0.35:t=fill",
        font="DejaVu Sans Mono", size=58, bold=1, upper=True,
        primary="&H00FFFFFF", secondary="&H0080FFFF", outline="&H00000000",
        outline_w=4, shadow=4, margin_v=380, border_style=1, back="&H80000000",
        title_color="white", title_box="black@0.5", title_font=FONT_BOLD,
        zoom_amp=0.04, zoom_period=5.0, punch_amp=0.03, beat=2.2,
        shake=4.0, pan=10.0, sfx="thump", pop_text=False,
    ),
    "emas-premium": dict(
        desc="Emas di atas hitam, serif mewah, zoom anggun. Buat produk premium/ucapan.",
        grade="eq=saturation=1.08:contrast=1.1:brightness=-0.02,vignette=PI/4.6",
        frame="drawbox=x=26:y=26:w=iw-52:h=ih-52:color=0xD4AF37@0.95:t=3,"
              "drawbox=x=40:y=40:w=iw-80:h=ih-80:color=0xD4AF37@0.55:t=2",
        font="DejaVu Serif", size=62, bold=1, upper=False,
        primary="&H0037AFD4", secondary="&H00EDE6D6", outline="&H00000000",
        outline_w=4, shadow=3, margin_v=360, border_style=1, back="&H80000000",
        title_color="0xD4AF37", title_box="black@0.6", title_font=FONT_SERIF,
        zoom_amp=0.045, zoom_period=8.0, punch_amp=0.0, beat=4.0,
        shake=0.0, pan=10.0, sfx="ding", pop_text=False,
    ),
}


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height", "-show_entries", "format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    dur = float(data["format"]["duration"])
    has_audio = any(s["codec_type"] == "audio" for s in data.get("streams", []))
    return dur, has_audio


# ----------------------------------------------------------------------------
# Caption: SRT, atau teks baris-per-baris (opsional "awal-akhir | teks").
# ----------------------------------------------------------------------------
def parse_captions(path, inline, duration):
    lines = []
    if inline:
        lines = [s.strip() for s in inline.split("|") if s.strip()]
    elif path:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        if path.lower().endswith(".srt") or "-->" in raw:
            blocks = re.split(r"\n\s*\n", raw.strip())
            segs = []
            for b in blocks:
                m = re.search(
                    r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)",
                    b)
                if not m:
                    continue
                g = [int(x) for x in m.groups()]
                start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                text = " ".join(
                    ln.strip() for ln in b.splitlines()
                    if ln.strip() and "-->" not in ln and not ln.strip().isdigit())
                if text:
                    segs.append((start, end, text))
            return segs
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return []
    segs, plain = [], []
    for ln in lines:
        m = re.match(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*\|\s*(.+)", ln)
        if m:
            segs.append((float(m.group(1)), float(m.group(2)), m.group(3).strip()))
        else:
            plain.append(ln)
    if plain:
        # Baris polos dibagi rata ke seluruh durasi (sisakan 0,3 dtk di ujung).
        span = max(duration - 0.3, 1.0)
        step = span / len(plain)
        for i, text in enumerate(plain):
            segs.append((i * step, min((i + 1) * step, duration), text))
    return sorted(segs)


def ass_time(t):
    t = max(t, 0)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass(segs, p, path):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{p['font']},{p['size']},{p['primary']},{p['secondary']},{p['outline']},{p['back']},{p['bold']},0,0,0,100,100,0,0,{p['border_style']},{p['outline_w']},{p['shadow']},2,70,70,{p['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for start, end, text in segs:
        if p["upper"]:
            text = text.upper()
        words = text.split()
        total = sum(len(w) + 1 for w in words) or 1
        dur_cs = max(int((end - start) * 100), len(words) * 8)
        parts = []
        for w in words:
            k = max(int(dur_cs * (len(w) + 1) / total), 6)
            parts.append("{\\k%d}%s" % (k, w))
        line = " ".join(parts)
        if p["pop_text"]:
            line = ("{\\fscx82\\fscy82\\t(0,140,\\fscx104\\fscy104)"
                    "\\t(140,280,\\fscx100\\fscy100)}") + line
        else:
            line = "{\\fad(120,120)}" + line
        events.append(
            f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Caption,,0,0,0,,{line}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")


# ----------------------------------------------------------------------------
# SFX orisinal hasil sintesis (bukan sampel pihak lain).
# ----------------------------------------------------------------------------
def synth_sfx_track(events, duration, path):
    """events: list (waktu, jenis). Hasil: WAV stereo 48 kHz sepanjang video."""
    n = int(duration * SR)
    buf = [0.0] * n
    rng = random.Random(20261225)

    def add(start, samples, gain):
        i0 = int(start * SR)
        for i, s in enumerate(samples):
            j = i0 + i
            if 0 <= j < n:
                buf[j] += s * gain

    for t, kind in events:
        if kind == "pop":
            dur = 0.14
            smp = []
            for i in range(int(dur * SR)):
                x = i / SR
                f = 620 * math.exp(-x * 14) + 170
                smp.append(math.sin(2 * math.pi * f * x) * math.exp(-x * 26))
            add(t, smp, 0.5)
        elif kind == "ding":
            dur = 0.55
            smp = []
            for i in range(int(dur * SR)):
                x = i / SR
                v = (math.sin(2 * math.pi * 1568 * x)
                     + 0.5 * math.sin(2 * math.pi * 2093 * x)
                     + 0.25 * math.sin(2 * math.pi * 3136 * x))
                smp.append(v * math.exp(-x * 7))
            add(t, smp, 0.32)
        elif kind == "thump":
            dur = 0.3
            smp = []
            for i in range(int(dur * SR)):
                x = i / SR
                f = 95 * math.exp(-x * 9) + 48
                smp.append(math.sin(2 * math.pi * f * x) * math.exp(-x * 13))
            add(t, smp, 0.65)
        elif kind == "whoosh":
            dur = 0.5
            smp = []
            prev = 0.0
            for i in range(int(dur * SR)):
                x = i / SR
                white = rng.uniform(-1, 1)
                # Bandpass kasar: beda dari rata-rata bergerak, sapuan via gain.
                prev = 0.82 * prev + 0.18 * white
                band = white - prev
                env = math.sin(math.pi * x / dur) ** 2
                smp.append(band * env)
            add(t, smp, 0.55)
    peak = max(1e-6, max(abs(v) for v in buf))
    scale = min(1.0, 0.89 / peak)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = b"".join(
            struct.pack("<hh", int(max(-1, min(1, v * scale)) * 32767),
                        int(max(-1, min(1, v * scale)) * 32767))
            for v in buf)
        wf.writeframes(frames)


def wrap_title(title, width=17):
    words, lines, cur = title.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines[:3])


def main():
    ap = argparse.ArgumentParser(description="Auto Motion Video (orisinal)")
    ap.add_argument("--input")
    ap.add_argument("--style", default="energi-kuning", choices=sorted(PRESETS))
    ap.add_argument("--output")
    ap.add_argument("--title", default="")
    ap.add_argument("--captions", help="file .txt (baris per caption) atau .srt")
    ap.add_argument("--caption-text", help="caption dipisah tanda |")
    ap.add_argument("--broll-dir", help="folder klip B-roll untuk disisipkan")
    ap.add_argument("--music", help="file backsound (di-ducking di bawah suara utama)")
    ap.add_argument("--max-duration", type=float, default=0)
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--preview-out", help="sekalian render preview 540x960 kecil")
    ap.add_argument("--list-styles", action="store_true")
    args = ap.parse_args()

    if args.list_styles:
        for name, p in PRESETS.items():
            print(f"{name:16s} {p['desc']}")
        return
    if not args.input or not args.output:
        ap.error("--input dan --output wajib (atau pakai --list-styles)")

    p = PRESETS[args.style]
    dur_in, has_audio = probe(args.input)
    duration = min(dur_in, args.max_duration) if args.max_duration else dur_in
    segs = parse_captions(args.captions, args.caption_text, duration)
    segs = [(s, min(e, duration), t) for s, e, t in segs if s < duration]

    tmp = tempfile.mkdtemp(prefix="auto-motion-")
    inputs = ["-i", args.input]
    idx = 1

    # --- B-roll: sisip mulai detik ke-4, tiap 7 detik, tampil 2 detik.
    broll_files = []
    if args.broll_dir and os.path.isdir(args.broll_dir):
        exts = (".mp4", ".mov", ".mkv", ".webm")
        broll_files = sorted(
            os.path.join(args.broll_dir, f) for f in os.listdir(args.broll_dir)
            if f.lower().endswith(exts))
    broll_plan = []  # (input_index, start, end)
    if broll_files and duration > 7:
        t, k = 4.0, 0
        while t + 1.5 < duration and k < 8:
            f = broll_files[k % len(broll_files)]
            inputs += ["-stream_loop", "-1", "-i", f]
            broll_plan.append((idx, t, min(t + 2.0, duration)))
            idx += 1
            t += 7.0
            k += 1

    music_idx = None
    if args.music:
        inputs += ["-stream_loop", "-1", "-i", args.music]
        music_idx = idx
        idx += 1

    # --- SFX track.
    sfx_idx = None
    if not args.no_sfx:
        events = []
        if args.title:
            events.append((0.05, "ding" if p["sfx"] == "ding" else "thump"))
        for s, _e, _t in segs:
            events.append((s, p["sfx"]))
        if p["punch_amp"] > 0 and not segs:
            t = 0.0
            while t < duration:
                events.append((t, p["sfx"]))
                t += p["beat"]
        sfx_path = os.path.join(tmp, "sfx.wav")
        synth_sfx_track(events, duration, sfx_path)
        inputs += ["-i", sfx_path]
        sfx_idx = idx
        idx += 1

    # --- Filtergraph video.
    beat_frames = max(int(p["beat"] * FPS), 1)
    zoom_expr = (
        f"1.04+{p['zoom_amp']}*(0.5-0.5*cos(2*PI*on/({FPS}*{p['zoom_period']})))"
        f"+{p['punch_amp']}*exp(-mod(on\\,{beat_frames})/4)")
    x_expr = (f"iw/2-(iw/zoom/2)+{p['pan']}*sin(2*PI*on/({FPS}*7))"
              f"+{p['shake']}*sin(on*2.7)*exp(-mod(on\\,{beat_frames})/3)")
    y_expr = (f"ih/2-(ih/zoom/2)+{p['shake']}*cos(on*3.1)"
              f"*exp(-mod(on\\,{beat_frames})/3)")
    vf = [
        f"[0:v]scale=1440:2560:force_original_aspect_ratio=increase,"
        f"crop=1440:2560,fps={FPS},"
        f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':d=1:s={W}x{H}:fps={FPS},"
        f"setsar=1[base]"
    ]
    cur = "base"
    for n, (bi, start, end) in enumerate(broll_plan):
        vf.append(
            f"[{bi}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},fps={FPS},setsar=1,setpts=PTS-STARTPTS[b{n}]")
        slide = (f"if(lt(t-{start:.2f}\\,0.3)\\,{W}*(1-(t-{start:.2f})/0.3)\\,0)")
        vf.append(
            f"[{cur}][b{n}]overlay=x='{slide}':y=0:"
            f"enable='between(t\\,{start:.2f}\\,{end:.2f})'[ov{n}]")
        cur = f"ov{n}"
    grade_frame = p["grade"] + ("," + p["frame"] if p["frame"] else "")
    vf.append(f"[{cur}]{grade_frame}[graded]")
    cur = "graded"
    if segs:
        ass_path = os.path.join(tmp, "captions.ass")
        build_ass(segs, p, ass_path)
        vf.append(f"[{cur}]ass={ass_path}[cap]")
        cur = "cap"
    if args.title:
        title_path = os.path.join(tmp, "title.txt")
        with open(title_path, "w", encoding="utf-8") as f:
            f.write(wrap_title(args.title.upper() if p["upper"] else args.title))
        vf.append(
            f"[{cur}]drawtext=fontfile={p['title_font']}:textfile={title_path}:"
            f"fontsize=66:fontcolor={p['title_color']}:box=1:"
            f"boxcolor={p['title_box']}:boxborderw=26:line_spacing=10:"
            f"text_align=C:x=(w-text_w)/2:y='150+46*exp(-t*4)':"
            f"alpha='if(lt(t\\,2.3)\\,1\\,max(0\\,1-(t-2.3)/0.4))':"
            f"enable='lt(t\\,2.8)'[titled]")
        cur = "titled"
    vf.append(f"[{cur}]format=yuv420p[vout]")

    # --- Filtergraph audio.
    af = []
    if has_audio:
        af.append(f"[0:a]aresample={SR},atrim=0:{duration:.3f},"
                  f"asetpts=PTS-STARTPTS[main]")
    else:
        af.append(f"anullsrc=r={SR}:cl=stereo,atrim=0:{duration:.3f}[main]")
    mix_labels = []
    if music_idx is not None:
        af.append(f"[{music_idx}:a]aresample={SR},atrim=0:{duration:.3f},"
                  f"asetpts=PTS-STARTPTS,volume=0.32[mus]")
        af.append("[main]asplit=2[mainmix][mainsc]")
        af.append("[mus][mainsc]sidechaincompress=threshold=0.02:ratio=9:"
                  "attack=18:release=320[musduck]")
        mix_labels += ["[mainmix]", "[musduck]"]
    else:
        mix_labels.append("[main]")
    if sfx_idx is not None:
        af.append(f"[{sfx_idx}:a]aresample={SR},volume=0.9[sfx]")
        mix_labels.append("[sfx]")
    af.append("".join(mix_labels)
              + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
              + "loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

    graph = ";\n".join(vf + af)

    cmd = (["ffmpeg", "-v", "error", "-y"] + inputs
           + ["-filter_complex", graph,
              "-map", "[vout]", "-map", "[aout]",
              "-t", f"{duration:.3f}",
              "-c:v", "libx264", "-preset", "fast", "-crf", "19",
              "-c:a", "aac", "-b:a", "160k",
              "-movflags", "+faststart", args.output])
    print("Render:", args.output, f"({args.style}, {duration:.1f} dtk, "
          f"{len(segs)} caption, {len(broll_plan)} sisipan B-roll)")
    subprocess.run(cmd, check=True)

    if args.preview_out:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", args.output,
             "-vf", "scale=540:960", "-c:v", "libx264", "-preset", "fast",
             "-crf", "28", "-c:a", "aac", "-b:a", "96k",
             "-movflags", "+faststart", args.preview_out], check=True)
        print("Preview:", args.preview_out)
    print("Selesai.")


if __name__ == "__main__":
    main()
