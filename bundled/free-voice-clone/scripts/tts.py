#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""free-voice-clone —— 免费、仅中英文的语音克隆命令行入口。

后端选择链（按顺序尝试，全部免费，绝不自动切换到付费服务）：
  1. local     本机 IndexTTS2 引擎（复用 indextts2-voice-clone 技能定位逻辑）
  2. api       自托管/付费 API（仅在 INDEXTTS_API_URL + INDEXTTS_API_KEY 都存在时）
  3. ms-demo   ModelScope 创空间 IndexTeam/IndexTTS-2.5 免费公共队列（需免费 token 才可程序化调用）
  4. hf-demo   IndexTeam 官方 Hugging Face Demo 免费公共队列（匿名可调用，无情感/语速参数）

用法：
    python tts.py --text "要合成的话" --voice ref.wav --output out.wav \
                  [--emotion "严肃、正式"] [--speed 1.0] [--timeout 600]

stdout 最后一行固定输出 JSON 结果摘要，日志一律走 stderr。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

# ----------------------------------------------------------------------
# 免费公共队列常量（后续可替换；不要在这里写入任何真实 token）
# ----------------------------------------------------------------------
FREE_MS_SPACE_URL = "https://indexteam-indextts-2-5.ms.show"  # ModelScope 创空间 IndexTeam/IndexTTS-2.5
FREE_MS_API_URL = "https://studio-indexteam-indextts-2-5.api-inference.modelscope.net"  # 程序化调用专用地址
FREE_HF_SPACE_URL = "https://indexteam-indextts.hf.space"     # IndexTeam 官方 IndexTTS Demo（匿名可用）
MODELSCOPE_TOKEN_ENV = "MODELSCOPE_API_TOKEN"                 # 免费注册即得，非付费
API_URL_ENV = "INDEXTTS_API_URL"
API_KEY_ENV = "INDEXTTS_API_KEY"

SIBLING_CLONE = Path.home() / ".workbuddy" / "skills" / "indextts2-voice-clone" / "scripts" / "clone.py"

ALLOWED_EXT = {".wav", ".mp3", ".ogg", ".m4a"}   # .m4a 会在调用前自动转码为 wav
CONVERT_EXT = {".m4a"}                            # 需要 ffmpeg 转码的格式
MIN_REF_SEC, MAX_REF_SEC = 3.0, 30.0
SPEED_MIN, SPEED_MAX = 0.5, 1.5

# ----------------------------------------------------------------------
# 情感映射：自然语言 → 8 维情感向量（顺序：喜/怒/哀/惧/厌恶/低落/惊喜/平静）
# ----------------------------------------------------------------------
EMO_RULES = [
    (("愤怒", "生气", "恼怒", "愤"), ("愤怒", [0, 1, 0, 0, 0, 0, 0, 0])),
    (("悲伤", "难过", "哀伤", "伤心"), ("悲伤", [0, 0, 1, 0, 0, 0, 0, 0])),
    (("恐惧", "害怕", "紧张"), ("恐惧", [0, 0, 0, 1, 0, 0, 0, 0])),
    (("厌恶", "讨厌", "鄙视"), ("厌恶", [0, 0, 0, 0, 1, 0, 0, 0])),
    (("低落", "沮丧", "失落", "忧伤"), ("低落", [0, 0, 0, 0, 0, 1, 0, 0])),
    (("惊讶", "惊喜", "震惊"), ("惊喜", [0, 0, 0, 0, 0, 0, 1, 0])),
    (("开心", "高兴", "愉快", "喜悦", "欢快"), ("开心", [1, 0, 0, 0, 0, 0, 0, 0])),
    (("温暖", "鼓励", "亲切", "温柔"), ("温暖", [0.5, 0, 0, 0, 0, 0, 0, 0.3])),
    (("严肃", "正式", "认真"), ("严肃", [0, 0, 0, 0, 0, 0, 0, 0.7])),
    (("平静", "冷静"), ("平静", [0, 0, 0, 0, 0, 0, 0, 1])),
]
DEFAULT_EMO = ("自然（默认，中性偏自然）", [0, 0, 0, 0, 0, 0, 0, 0.4])


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def map_emotion(text: str | None):
    """把自然语言情感指令映射为 (标签, 8维向量, 是否显式匹配)。"""
    if not text or not text.strip():
        return DEFAULT_EMO[0], DEFAULT_EMO[1], False
    t = text.strip()
    for keys, (label, vec) in EMO_RULES:
        if any(k in t for k in keys):
            return label, vec, True
    # 未命中关键词：原样透传标签，向量取默认中性（提示拼接给支持文本情感的接口）
    return t, DEFAULT_EMO[1], False


def detect_lang(text: str) -> str:
    """含 CJK 字符一律 zh（IndexTTS 原生支持中英混合），否则 en。"""
    if re.search(r"[\u4e00-\u9fff]", text):
        return "zh"
    return "en"


FFMPEG_DL_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
_ffmpeg_ensured = False


def _ffmpeg_tool_dirs():
    """ffmpeg/ffprobe 候选目录（按优先级）：HyperFrames 专用环境变量 → 项目工具目录 → 技能自带 tools/ → 常见位置。"""
    dirs = []
    for key in ("HYPERFRAMES_FFMPEG_PATH", "HYPERFRAMES_FFPROBE_PATH"):
        v = os.environ.get(key)
        if v:
            d = Path(v).parent
            if d not in dirs:
                dirs.append(d)
    # 技能自带 tools/（发布版放这里）优先于系统常见位置；不含任何私人路径。
    candidates = [str(Path(__file__).resolve().parent.parent / "tools")]
    for var in ("ProgramFiles", "PROGRAMFILES", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            candidates += [
                str(Path(base) / "ffmpeg" / "bin"),
                str(Path(base) / "Microsoft" / "WinGet" / "Links"),
            ]
    candidates += [str(Path.home() / "scoop" / "apps" / "ffmpeg" / "current" / "bin"),
                   "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"]
    for cand in candidates:
        d = Path(cand)
        if d not in dirs:
            dirs.append(d)
    return dirs


def _ensure_ffmpeg_tools() -> None:
    """本机没有 ffmpeg 时，自动下载一次静态版到首个候选工具目录（约 110MB，仅一次）。"""
    global _ffmpeg_ensured
    if _ffmpeg_ensured or find_tool("ffmpeg") and find_tool("ffprobe"):
        _ffmpeg_ensured = True
        return
    _ffmpeg_ensured = True
    if sys.platform != "win32":
        return
    import io
    import zipfile

    tools_dir = Path(_ffmpeg_tool_dirs()[0])
    tools_dir.mkdir(parents=True, exist_ok=True)
    log("本机未找到 ffmpeg，正在自动下载静态版（约 110MB，仅首次）...")
    try:
        req = urllib.request.Request(FFMPEG_DL_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=600) as resp:
            buf = io.BytesIO(resp.read())
        with zipfile.ZipFile(buf) as z:
            for member in z.namelist():
                base = member.rsplit("/", 1)[-1]
                if base in ("ffmpeg.exe", "ffprobe.exe"):
                    (tools_dir / base).write_bytes(z.read(member))
        log("ffmpeg 下载安装完成: %s" % tools_dir)
    except Exception as e:  # noqa: BLE001
        log("ffmpeg 自动下载失败: %s（.m4a 等格式将不可用，请手动安装 ffmpeg 或改用 wav/mp3/ogg）" % e)


def find_tool(name: str):
    """按优先级找 ffmpeg/ffprobe：PATH → HyperFrames 环境变量 → 项目工具目录 → 技能自带 tools/ → 常见位置。"""
    p = shutil.which(name)
    if p:
        return p
    for d in _ffmpeg_tool_dirs():
        c = Path(d) / (name + ".exe")
        if c.is_file():
            return str(c)
    return None


def wav_duration(path: Path):
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return None


def audio_duration(path: Path):
    d = wav_duration(path)
    if d is None:
        ffprobe = find_tool("ffprobe")
        if ffprobe:
            try:
                r = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", str(path)],
                    capture_output=True, text=True, timeout=30,
                )
                d = float(r.stdout.strip())
            except Exception:
                d = None
    return d


def _is_cross_lang(lang: str, text: str) -> bool:
    """中英混合文本，或目标语言与参考音频可能不同语言（无法可靠识别参考语言，按保守提示）。
    先剔除 URL/域名/纯字母数字编号，避免"中文句子里带个网址"被误判为跨语言。"""
    stripped = re.sub(
        r"(https?://\S+)|([A-Za-z0-9][A-Za-z0-9._-]*\.(?:com|cn|net|org|io|edu|gov)\b\S*)",
        " ", text)
    if lang == "zh" and re.search(r"[A-Za-z]{3,}", stripped):
        return True
    if lang == "en" and re.search(r"[A-Za-z]{3,}", stripped):
        return True  # 中文参考 + 英文文本属于跨语言克隆，统一给出保守提示
    return False


def similarity_hint(duration, ext: str, mixed_lang: bool) -> str:
    """基于参考音频质量的定性相似度提示（不伪造精确数值）。"""
    notes = []
    if duration is None:
        level = "中"
        notes.append("无法解析参考音频时长，按中等置信估计")
    elif 5.0 <= duration <= 15.0:
        level = "高"
    elif MIN_REF_SEC <= duration < 5.0 or 15.0 < duration <= 20.0:
        level = "中"
    else:
        level = "中" if duration <= MAX_REF_SEC else "低"
    if ext in (".mp3", ".ogg"):
        level = level if level == "低" else "中" if level == "高" else level
        notes.append("参考音频为有损压缩格式，音色特征可能有损")
    if mixed_lang:
        notes.append("跨语言场景，相似度可能低于同语言场景")
    return level, notes


# ----------------------------------------------------------------------
# 后端 1：本机 IndexTTS2 引擎（复用 indextts2-voice-clone 技能）
# ----------------------------------------------------------------------
def try_local(text, ref, out, lang, speed, emo_label, emo_vec) -> tuple[bool, str]:
    if not SIBLING_CLONE.is_file():
        return False, "本机未找到 indextts2-voice-clone 技能，跳过本地引擎"
    probe = subprocess.run(
        [sys.executable, str(SIBLING_CLONE), "--help"],
        capture_output=True, text=True, timeout=60,
    )
    cmd = [sys.executable, str(SIBLING_CLONE),
           "--ref", str(ref), "--text", text, "--out", str(out), "--lang", lang]
    if speed and speed != 1.0:
        cmd += ["--speed", str(speed)]
    if "--emo-vector" in (probe.stdout + probe.stderr) and any(emo_vec):
        cmd += ["--emo-vector", ",".join(str(v) for v in emo_vec)]
    log("[local] 运行本地引擎: %s" % " ".join(cmd[:4]) + " ...")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    except subprocess.TimeoutExpired:
        return False, "本地引擎执行超时"
    if r.returncode == 0 and out.is_file() and out.stat().st_size > 1024:
        return True, "本地引擎合成成功"
    tail = (r.stderr or r.stdout or "").strip().splitlines()
    return False, "本地引擎失败: %s" % (tail[-1][:200] if tail else "未知错误")


# ----------------------------------------------------------------------
# 后端 2：自托管 / 付费 API（仅在环境变量显式配置时启用）
# ----------------------------------------------------------------------
def try_api(text, ref, out, lang, speed, emo_label, emo_vec) -> tuple[bool, str]:
    url, key = os.environ.get(API_URL_ENV), os.environ.get(API_KEY_ENV)
    if not url or not key:
        return False, "未配置 %s / %s，跳过 API 后端" % (API_URL_ENV, API_KEY_ENV)
    payload = {
        "text": text, "lang": lang, "speed": speed or 1.0,
        "emotion_label": emo_label,
        "emotion_vector": emo_vec,  # 8 维：喜/怒/哀/惧/厌恶/低落/惊喜/平静
        "reference_audio_base64": base64.b64encode(ref.read_bytes()).decode(),
    }
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer %s" % key},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            ctype = resp.headers.get("Content-Type", "")
            body = resp.read()
        if "audio" in ctype:
            out.write_bytes(body)
        else:
            data = json.loads(body)
            audio_b64 = data.get("audio_base64") or data.get("audio") or data.get("data", {}).get("audio_base64")
            if not audio_b64:
                return False, "API 返回中没有音频字段: %s" % str(data)[:200]
            out.write_bytes(base64.b64decode(audio_b64))
        if out.is_file() and out.stat().st_size > 1024:
            return True, "API 合成成功"
        return False, "API 返回的音频为空"
    except Exception as e:  # noqa: BLE001
        return False, "API 调用失败: %s" % e


# ----------------------------------------------------------------------
# 后端 3/4：免费公共队列（gradio Demo）
# ----------------------------------------------------------------------
def ensure_gradio_client():
    try:
        import gradio_client  # noqa: F401
        return True
    except ImportError:
        pass
    log("[demo] gradio_client 未安装，尝试自动安装（纯 Python 轻量包）...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "--user", "gradio_client"],
            check=True, timeout=300,
        )
    except Exception as e:  # noqa: BLE001
        log("[demo] 自动安装失败: %s" % e)
        return False
    try:
        import gradio_client  # noqa: F401
        return True
    except ImportError:
        return False


def pick_endpoint(client):
    """在远端 gradio 应用中找『音频输入 + 文本输入』的合成端点，返回 (api_name, 参数名顺序)。"""
    info = client.view_api(return_format="dict", print_info=False)
    candidates = {}
    for group in ("named_endpoints", "unnamed_endpoints"):
        for name, spec in (info.get(group) or {}).items():
            params = spec.get("parameters") or []
            comps = [p.get("component", "") for p in params]
            if any("Audio" in c for c in comps) and any(c in ("Textbox", "Text") for c in comps):
                candidates[name] = params
    if not candidates:
        return None, None
    # 优先官方命名端点 /gen_single
    name = "/gen_single" if "/gen_single" in candidates else sorted(candidates, key=len)[0]
    params = candidates[name]
    audio_idx = next(i for i, p in enumerate(params) if "Audio" in p.get("component", ""))
    text_idx = next(i for i, p in enumerate(params) if p.get("component") in ("Textbox", "Text"))
    return name, (audio_idx, text_idx)


def gradio_clone(space_url, text, ref, out, token=None, timeout=600) -> tuple[bool, str]:
    if not ensure_gradio_client():
        return False, "gradio_client 不可用（自动安装失败）"
    from gradio_client import Client, handle_file
    kwargs = {"verbose": False, "download_files": False}
    if token:
        kwargs["headers"] = {"Authorization": "Bearer %s" % token}
    try:
        client = Client(space_url, **kwargs)
    except Exception as e:  # noqa: BLE001
        return False, "连接 %s 失败: %s" % (space_url, str(e)[:200])
    try:
        api_name, order = pick_endpoint(client)
        if api_name is None:
            return False, "%s 上未找到可用的克隆端点" % space_url
        args = [None, None]
        args[order[0]] = handle_file(str(ref))
        args[order[1]] = text
        result = client.predict(*args, api_name=api_name)
    except Exception as e:  # noqa: BLE001
        detail = str(e).strip() or "服务端未返回详情"
        return False, "调用 %s 失败: %s: %s（公共 Demo 可能暂时不可用、限流或排队过载）" % (
            space_url, type(e).__name__, detail[:150])

    # 结果可能是 (filepath, url) 元组 / FileData / 纯路径
    src = None
    if isinstance(result, (list, tuple)) and result:
        src = result[0] or (result[1] if len(result) > 1 else None)
        if isinstance(src, str) and src.startswith("http"):
            pass
        elif isinstance(result[1], str) and result[1].startswith("http"):
            src = result[1]
    elif isinstance(result, str):
        src = result
    else:
        src = getattr(result, "path", None) or getattr(result, "url", None)
    try:
        if src and str(src).startswith("http"):
            with urllib.request.urlopen(str(src), timeout=300) as resp:
                out.write_bytes(resp.read())
        elif src and Path(src).is_file():
            out.write_bytes(Path(src).read_bytes())
        else:
            return False, "未拿到音频结果: %r" % (result if not isinstance(result, bytes) else "bytes")
    except Exception as e:  # noqa: BLE001
        return False, "下载音频失败: %s" % e
    if out.is_file() and out.stat().st_size > 1024:
        return True, "免费公共队列合成成功"
    return False, "免费公共队列返回的音频为空"


def try_ms_demo(text, ref, out, lang, speed, emo_label, emo_vec, timeout) -> tuple[bool, str]:
    """ModelScope IndexTTS-2.5 免费公共队列（API 专用地址 + 免费 token，支持情感向量与语速）。"""
    token = os.environ.get(MODELSCOPE_TOKEN_ENV)
    if not token:
        return False, ("ModelScope IndexTTS-2.5 免费队列需要免费 token（环境变量 %s，魔搭注册即得）；"
                       "当前未配置，跳过" % MODELSCOPE_TOKEN_ENV)
    if not ensure_gradio_client():
        return False, "gradio_client 不可用（自动安装失败），无法调用 ModelScope 免费队列"
    from gradio_client import Client, handle_file
    try:
        client = Client(FREE_MS_API_URL, verbose=False, download_files=False,
                        headers={"Authorization": "Bearer %s" % token})
    except Exception as e:  # noqa: BLE001
        return False, "连接 %s 失败: %s: %s（检查 token 是否有效）" % (
            FREE_MS_API_URL, type(e).__name__, str(e)[:150])
    try:
        # 情感控制方式：有显式情感指令时用 8 维向量，否则跟随参考音频
        use_vec = any(emo_vec) and emo_label != "自然（默认，中性偏自然）"
        kwargs = dict(
            emo_control_method="使用情感向量控制" if use_vec else "与音色参考音频相同",
            prompt=handle_file(str(ref)),
            text=text,
            lang_choice="ZH" if lang == "zh" else "EN",
            emo_ref_path=None,
            emo_weight=0.65,
            emo_text=str(emo_label) if use_vec else "",
            emo_random=False,
            max_text_tokens_per_segment=120,
            duration_factor=1.0 / (speed or 1.0),  # >1 更慢；speed 倍率取倒数
            # 以下为该端点要求显式传值的默认采样参数（与官方 WebUI 默认一致）
            param_18=True,   # do_sample
            param_19=0.8,    # top_p
            param_20=30,     # top_k
            param_21=0.8,    # temperature
            param_22=0.0,    # length_penalty
            param_23=3,      # num_beams
            param_24=10.0,   # repetition_penalty
            param_25=1500,   # max_mel_tokens
        )
        if use_vec:
            for i, v in enumerate(emo_vec, 1):
                kwargs["vec%d" % i] = float(v)
        result = client.predict(**kwargs, api_name="/gen_single")
    except Exception as e:  # noqa: BLE001
        detail = str(e).strip() or "服务端未返回详情"
        return False, "调用 ModelScope 免费队列失败: %s: %s（可能排队过载，可稍后重试）" % (
            type(e).__name__, detail[:150])

    src = None
    if isinstance(result, dict):
        # gradio 的 gr.update(...) 返回 {'__type__': 'update', 'value': <FileData>}
        inner = result.get("value", result)
        if isinstance(inner, dict):
            src = inner.get("url") or inner.get("path")
        else:
            src = getattr(inner, "url", None) or getattr(inner, "path", None)
    elif isinstance(result, (list, tuple)) and result:
        src = result[0] or (result[1] if len(result) > 1 else None)
        if not (isinstance(src, str) and src.startswith("http")) and \
                isinstance(result[1], str) and result[1].startswith("http"):
            src = result[1]
    elif isinstance(result, str):
        src = result
    else:
        src = getattr(result, "path", None) or getattr(result, "url", None)
    try:
        if src and str(src).startswith("http"):
            # 注意：结果文件下载不能带 SDK token（ms.show 对携带 SDK token 的请求返回 403），
            # 且需要浏览器 UA；与调用生成端点（api-inference 域名 + Bearer）是两套规则
            req = urllib.request.Request(str(src), headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                out.write_bytes(resp.read())
        elif src and Path(src).is_file():
            out.write_bytes(Path(src).read_bytes())
        else:
            return False, "未拿到音频结果: %r" % (result if not isinstance(result, bytes) else "bytes")
    except Exception as e:  # noqa: BLE001
        return False, "下载音频失败: %s" % e
    if out.is_file() and out.stat().st_size > 1024:
        return True, "IndexTTS-2.5 免费公共队列合成成功"
    return False, "免费公共队列返回的音频为空"


def try_hf_demo(text, ref, out, timeout):
    ok, msg = gradio_clone(FREE_HF_SPACE_URL, text, ref, out, timeout=timeout)
    return ok, "IndexTTS 官方 Demo 免费公共队列: " + msg


# ----------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------
def parse_args(argv=None):
    p = argparse.ArgumentParser(description="free-voice-clone 免费中英文语音克隆")
    p.add_argument("--text", required=True, help="要合成的文本（中文/英文/中英混合）")
    p.add_argument("--voice", required=True, help="参考音频路径（.wav/.mp3/.ogg，3-30 秒）")
    p.add_argument("--output", required=True, help="输出 wav 路径")
    p.add_argument("--emotion", default=None, help="自然语言情感指令，如『严肃、正式』")
    p.add_argument("--speed", type=float, default=1.0, help="语速 0.5-1.5，默认 1.0")
    p.add_argument("--timeout", type=int, default=600, help="免费公共队列超时秒数，默认 600")
    return p.parse_args(argv)


def fail(message, suggestion, notes=None):
    print(json.dumps({
        "status": "error", "message": message, "suggestion": suggestion,
        "notes": notes or [],
    }, ensure_ascii=False))
    return 1


def main(argv=None) -> int:
    args = parse_args(argv)
    notes = []

    # --- 输入校验 ---
    text = (args.text or "").strip()
    if not text:
        return fail("目标文本为空", "请提供要合成的文本内容，例如 --text \"你好，世界\"")

    speed = args.speed
    if speed is None:
        speed = 1.0
    if not (SPEED_MIN <= speed <= SPEED_MAX):
        notes.append("语速 %.2f 超出 0.5-1.5 范围，已截断" % speed)
        speed = max(SPEED_MIN, min(SPEED_MAX, speed))

    voice = Path(args.voice)
    if not voice.is_file():
        return fail("参考音频不存在: %s" % voice, "请确认参考音频路径正确")
    ext = voice.suffix.lower()
    if ext not in ALLOWED_EXT:
        return fail(
            "不支持的参考音频格式: %s（支持 .wav / .mp3 / .ogg / .m4a）" % ext,
            "请用 ffmpeg 转码，例如: ffmpeg -i in.flac -ar 22050 -ac 1 out.wav",
        )

    dur = audio_duration(voice)
    if dur is not None:
        if dur < MIN_REF_SEC:
            return fail(
                "参考音频太短（%.1f 秒，要求 3-30 秒）" % dur,
                "请提供至少 3 秒的录音；建议 5-15 秒干净人声以获得更好效果",
            )
        if dur > MAX_REF_SEC:
            return fail(
                "参考音频太长（%.1f 秒，要求 3-30 秒）" % dur,
                "请截取其中最清晰的 5-15 秒；可用 ffmpeg: ffmpeg -i in.wav -ss 0 -t 10 clip.wav",
            )
    else:
        notes.append("无法解析参考音频时长（非 PCM wav 且无 ffprobe），已跳过时长校验")

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    # m4a 等格式先自动转码为 wav（IndexTTS 各后端以 wav 喂入最稳）
    if ext in CONVERT_EXT:
        _ensure_ffmpeg_tools()
        ffmpeg = find_tool("ffmpeg")
        if not ffmpeg:
            return fail(
                "检测到 .m4a 参考音频但本机没有 ffmpeg，无法自动转码",
                "请安装 ffmpeg 后重试（https://www.gyan.dev/ffmpeg/builds/），"
                "或手动转换: ffmpeg -i in.m4a -ar 22050 -ac 1 out.wav",
            )
        converted = out.parent / (voice.stem + "_fvcbi_converted.wav")
        try:
            subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-i", str(voice),
                 "-ar", "22050", "-ac", "1", str(converted)],
                check=True, timeout=120, capture_output=True,
            )
        except Exception as e:  # noqa: BLE001
            return fail("m4a 自动转码失败: %s" % e,
                        "请手动转换: ffmpeg -i in.m4a -ar 22050 -ac 1 out.wav")
        if not converted.is_file() or converted.stat().st_size < 1024:
            return fail("m4a 转码后音频为空", "请检查参考音频是否损坏")
        voice = converted
        notes.append("已自动将 .m4a 参考音频转码为 wav（22050Hz 单声道）")

    lang = detect_lang(text)
    emo_label, emo_vec, emo_matched = map_emotion(args.emotion)
    if args.emotion and not emo_matched:
        notes.append("情感指令『%s』未命中预设映射，已按中性语气合成" % args.emotion)

    hint, hint_notes = similarity_hint(dur, ext, mixed_lang=_is_cross_lang(lang, text))
    notes += hint_notes

    backends = [
        ("local", "IndexTTS 2.5（本机引擎）", True,
         lambda: try_local(text, voice, out, lang, speed, emo_label, emo_vec)),
        ("api", "IndexTTS2 自托管 API", False,
         lambda: try_api(text, voice, out, lang, speed, emo_label, emo_vec)),
        ("ms-demo", "IndexTTS-2.5（ModelScope 免费公共队列）", True,
         lambda: try_ms_demo(text, voice, out, lang, speed, emo_label, emo_vec, args.timeout)),
        ("hf-demo", "IndexTTS（官方 Demo 免费公共队列）", True,
         lambda: try_hf_demo(text, voice, out, args.timeout)),
    ]
    for key, model, free_tier, fn in backends:
        ok, msg = fn()
        log("[%s] %s" % (key, msg))
        notes.append(msg)
        if ok:
            out_dur = audio_duration(out)
            if key == "hf-demo" and args.emotion:
                notes.append("当前免费 Demo 不支持情感/语速参数，已按默认语气合成（情感指令未生效）")
            if key == "hf-demo" and (speed or 1.0) != 1.0:
                notes.append("当前免费 Demo 不支持语速参数，按 1.0x 合成")
            print(json.dumps({
                "status": "ok",
                "output": str(out.resolve()),
                "model": model,
                "backend": key,
                "free_tier": free_tier,
                "ref_duration_sec": round(dur, 2) if dur is not None else None,
                "output_duration_sec": round(out_dur, 2) if out_dur is not None else None,
                "emotion": emo_label,
                "speed": speed,
                "lang": lang,
                "similarity_hint": hint,
                "notes": notes,
            }, ensure_ascii=False))
            return 0

    return fail(
        "所有免费合成路径均不可用",
        "可尝试：① 免费注册魔搭 ModelScope 并设置环境变量 MODELSCOPE_API_TOKEN 后重试；"
        "② 本地部署 IndexTTS2 引擎（indextts2-voice-clone 技能的 bootstrap.py）；"
        "③ 配置自托管 INDEXTTS_API_URL / INDEXTTS_API_KEY。本技能不会自动切换到付费服务。",
        notes,
    )


if __name__ == "__main__":
    sys.exit(main())
