from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import wave

import numpy as np


TARGET_SR = 24000

EMOTION_TO_REF_STYLE: dict[str, str] = {
    "observando": "normal",
    "contente": "normal",
    "curioso": "normal",
    "confuso": "normal",
    "triste": "triste",
    "dormindo": "triste",
    "entediado": "triste",
    "envergonhado": "triste",
    "bravo": "bravo",
    "sarcastico": "bravo",
    "dramatico": "bravo",
    "assustado": "bravo",
    "feliz": "animado",
    "empolgado": "animado",
    "apaixonado": "animado",
    "travesso": "animado",
    "inspirado": "animado",
    "orgulhoso": "animado",
}

PHONETIC_REPLACEMENTS = (
    (r"\bPawMind\b", "pau máind"),
    (r"\bPetOS\b", "pét ó ésse"),
    (r"\bPawOS\b", "pau ó ésse"),
    (r"\bDokkie\b", "dóki"),
    (r"\bPalacio\b", "palácio"),
    (r"\bLupy\b", "lúpi"),
    (r"\bDelphy\b", "délfi"),
    (r"\bLuke\b", "lúki"),
    (r"\bJetpack\b", "jét péqui"),
    (r"\bAfterburner\b", "áfter bârner"),
    (r"\bVS\s*Code\b", "vê ésse côudi"),
    (r"\bPython\b", "páiton"),
    (r"\bDiscord\b", "discórdi"),
    (r"\bGoogle\b", "gúgol"),
    (r"\bSteam\b", "istím"),
    (r"\bMinecraft\b", "mainecréfti"),
    (r"\bCPU\b", "cê pê u"),
    (r"\bGPU\b", "gê pê u"),
    (r"\bVRAM\b", "vê rã"),
    (r"\bRAM\b", "rã"),
    (r"\bFPS\b", "éfe pê ésse"),
    (r"\bWi-?Fi\b", "uái fái"),
    (r"\bCUDA\b", "cúda"),
    (r"\bUSB\b", "u ésse bê"),
    (r"\bPDF\b", "pê dê éfe"),
    (r"\bPIX\b", "pícs"),
    (r"\bOK\b", "okêi"),
    (r"\bIA\b", "i á"),
    (r"\bYouTube\b", "iutúbi"),
    (r"\bWhatsApp\b", "uáts ápi"),
    (r"\bSpotify\b", "ispótifai"),
    (r"\bLoop\b", "lúpi"),
)

_PT_UNIDADES = (
    "zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove",
    "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove",
)
_PT_DEZENAS = (
    "", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa",
)
_PT_CENTENAS = (
    "", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos",
)


def _pt_below_1000(n: int) -> str:
    if n == 100:
        return "cem"
    parts: list[str] = []
    c = n // 100
    r = n % 100
    if c:
        parts.append(_PT_CENTENAS[c])
    if r < 20:
        if r > 0 or not parts:
            parts.append(_PT_UNIDADES[r])
    else:
        d = r // 10
        u = r % 10
        parts.append(_PT_DEZENAS[d])
        if u:
            parts.append(_PT_UNIDADES[u])
    return " e ".join(parts)


def _int_to_pt(n: int) -> str:
    val = int(n)
    if val < 0:
        return f"menos {_int_to_pt(-val)}"
    if val < 1000:
        return _pt_below_1000(val)
    if val < 1_000_000:
        mil = val // 1000
        rest = val % 1000
        head = "mil" if mil == 1 else f"{_pt_below_1000(mil)} mil"
        if rest == 0:
            return head
        sep = " e " if (rest < 100 or rest % 100 == 0) else " "
        return f"{head}{sep}{_pt_below_1000(rest)}"
    return str(val)


def normalize_ptbr_text(text: str) -> str:
    s = str(text or "").strip()
    if not s:
        return ""
    s = re.sub(r"https?://\S+", "link", s)
    for pat, rep in PHONETIC_REPLACEMENTS:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)

    def _money(m: re.Match) -> str:
        reais = int(m.group(1).replace(".", ""))
        cents_str = (m.group(2) or "").ljust(2, "0")[:2]
        cents = int(cents_str) if m.group(2) else 0
        out = f"{_int_to_pt(reais)} {'real' if reais == 1 else 'reais'}"
        if cents > 0:
            out += f" e {_int_to_pt(cents)} {'centavo' if cents == 1 else 'centavos'}"
        return out

    s = re.sub(r"R\$\s*(\d+(?:\.\d{3})*)(?:,(\d{1,2}))?", _money, s, flags=re.IGNORECASE)
    s = re.sub(
        r"\b(\d{1,2}):(\d{2})\b",
        lambda m: f"{_int_to_pt(int(m.group(1)))} horas"
        + ("" if int(m.group(2)) == 0 else f" e {_int_to_pt(int(m.group(2)))}"),
        s,
    )
    s = re.sub(r"(-?\d+)\s*°\s*C\b", lambda m: f"{_int_to_pt(int(m.group(1)))} graus", s, flags=re.IGNORECASE)
    s = re.sub(r"(\d+)\s*%", lambda m: f"{_int_to_pt(int(m.group(1)))} por cento", s)
    s = re.sub(
        r"\bv(\d+)\.(\d+)\.(\d+)\b",
        lambda m: f"versão {_int_to_pt(int(m.group(1)))} ponto {_int_to_pt(int(m.group(2)))} ponto {_int_to_pt(int(m.group(3)))}",
        s,
        flags=re.IGNORECASE,
    )
    def _decimal(m: re.Match) -> str:
        frac = m.group(2)
        if frac.startswith("0") and len(frac) > 1:
            zeros = " ".join("zero" for _ in range(len(frac) - len(frac.lstrip("0"))))
            tail = frac.lstrip("0")
            frac_txt = f"{zeros} {_int_to_pt(int(tail))}".strip() if tail else zeros
        else:
            frac_txt = _int_to_pt(int(frac))
        return f"{_int_to_pt(int(m.group(1)))} vírgula {frac_txt}"

    s = re.sub(r"\b(\d+),(\d+)\b", _decimal, s)
    s = re.sub(r"\b(\d+)\b", lambda m: _int_to_pt(int(m.group(1))), s)
    s = s.lower()
    s = re.sub(r"\.{2,}", ", ", s)
    s = re.sub(r"([!?])\1+", r"\1", s)
    s = re.sub(r"[^a-zàáâãéêíóôõúç0-9\s.,!?;:\-']", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = s.lstrip(".,!?;:-' ")
    s = re.sub(r"[,;:\-\s]+$", "", s).strip()
    if s and s[-1] not in ".!?":
        s += "."
    return s


def pick_ref_style(emotion: str, delivery: str) -> str:
    d = str(delivery or "normal").strip().lower()
    if d == "whisper":
        return "triste"
    if d == "shout":
        return "bravo"
    return EMOTION_TO_REF_STYLE.get(str(emotion or "observando").strip().lower(), "normal")


def _split_long_piece(piece: str, max_chars: int) -> list[str]:
    if len(piece) <= max_chars:
        return [piece]
    words = piece.split()
    res: list[str] = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur = f"{cur} {w}"
        else:
            res.append(cur)
            cur = w
    if cur:
        res.append(cur)
    return res or [piece[:max_chars]]


def _split_chunks(text: str, max_chars: int = 165) -> list[str]:
    clean = str(text or "").strip()
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]
    raw_parts = re.split(r"(?<=[.!?])\s+", clean)
    parts: list[str] = []
    for rp in raw_parts:
        rp = rp.strip()
        if rp:
            parts.extend(_split_long_piece(rp, max_chars))
    out: list[str] = []
    buf = ""
    for p in parts:
        if not buf:
            buf = p
        elif len(buf) + 1 + len(p) <= max_chars:
            buf = f"{buf} {p}"
        else:
            out.append(buf)
            buf = p
    if buf:
        out.append(buf)
    return out or [clean]


def _load_wav_mono_f32(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = int(wf.getframerate())
        ch = int(wf.getnchannels())
        sw = int(wf.getsampwidth())
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    else:
        arr = np.zeros(0, dtype=np.float32)
    if ch > 1 and arr.size >= ch:
        arr = arr[: (arr.size // ch) * ch].reshape(-1, ch).mean(axis=1)
    return arr.astype(np.float32), sr


def _load_local_vocos(hf_cache: str, device: str):
    import torch
    from vocos import Vocos

    if hf_cache:
        snaps_dir = Path(hf_cache) / "hub" / "models--charactr--vocos-mel-24khz" / "snapshots"
        if snaps_dir.is_dir():
            snaps = sorted(
                (p for p in snaps_dir.iterdir() if p.is_dir()),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            for snap in snaps:
                cfg = snap / "config.yaml"
                weights = snap / "pytorch_model.bin"
                if cfg.is_file() and weights.is_file():
                    voc = Vocos.from_hparams(str(cfg))
                    sd = torch.load(str(weights), map_location="cpu", weights_only=True)
                    voc.load_state_dict(sd)
                    return voc.to(device).eval()
    prev_offline = os.environ.pop("HF_HUB_OFFLINE", None)
    try:
        return Vocos.from_pretrained("charactr/vocos-mel-24khz").to(device).eval()
    finally:
        if prev_offline is not None:
            os.environ["HF_HUB_OFFLINE"] = prev_offline


class NeuralVoiceRunner:
    def __init__(self, registry_path: Path):
        self.registry_path = Path(registry_path)
        self.device = "cpu"
        self.vocoder = None
        self.active_pet = ""
        self.active_model = None
        self.active_manifest: dict = {}
        self.active_model_dir: Path | None = None
        self.ref_cache: dict[str, dict] = {}
        self._inited = False

    def _read_registry(self) -> dict:
        if not self.registry_path.is_file():
            return {}
        try:
            return json.loads(self.registry_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _ensure_base(self):
        if self._inited:
            return
        reg = self._read_registry()
        hf_cache = str(reg.get("hf_cache", "")).strip()
        if hf_cache:
            os.environ["HF_HOME"] = hf_cache
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
        import torch

        if torch.cuda.is_available():
            self.device = "cuda"
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
        else:
            self.device = "cpu"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.vocoder = _load_local_vocos(hf_cache, self.device)
        self._inited = True

    def _ensure_pet(self, pet_id: str) -> bool:
        pid = str(pet_id or "").strip().lower()
        if not pid:
            return False
        if self.active_pet == pid and self.active_model is not None:
            return True
        self._ensure_base()
        reg = self._read_registry()
        entry = (reg.get("voices") or {}).get(pid)
        if not isinstance(entry, dict):
            return False
        model_dir = Path(str(entry.get("model_dir", "")))
        ckpt_path = Path(str(entry.get("checkpoint", model_dir / "model.safetensors")))
        vocab_path = Path(str(entry.get("vocab", model_dir / "vocab.txt")))
        manifest_path = Path(str(entry.get("manifest", model_dir / "manifest.json")))
        if not (ckpt_path.is_file() and vocab_path.is_file() and manifest_path.is_file()):
            return False

        import safetensors.torch as st
        import torch

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            from f5_tts.model import CFM, DiT
            from f5_tts.model.utils import get_tokenizer

            if self.active_model is not None:
                self.active_model = None
                self.ref_cache.clear()
                self.active_pet = ""
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            arch = manifest.get("architecture") or {}
            vocab_char_map, vocab_size = get_tokenizer(str(vocab_path), "custom")
            model = CFM(
                transformer=DiT(
                    dim=int(arch.get("dim", 1024)),
                    depth=int(arch.get("depth", 22)),
                    heads=int(arch.get("heads", 16)),
                    ff_mult=int(arch.get("ff_mult", 2)),
                    text_dim=int(arch.get("text_dim", 512)),
                    text_mask_padding=bool(arch.get("text_mask_padding", False)),
                    conv_layers=int(arch.get("conv_layers", 4)),
                    pe_attn_head=arch.get("pe_attn_head", 1),
                    text_num_embeds=vocab_size,
                    mel_dim=int(arch.get("mel_dim", 100)),
                    checkpoint_activations=False,
                ),
                mel_spec_kwargs=dict(
                    n_fft=1024,
                    hop_length=256,
                    win_length=1024,
                    n_mel_channels=int(arch.get("mel_dim", 100)),
                    target_sample_rate=int(arch.get("sample_rate", TARGET_SR)),
                    mel_spec_type="vocos",
                ),
                odeint_kwargs=dict(method="euler"),
                vocab_char_map=vocab_char_map,
            )
            sd = st.load_file(str(ckpt_path), device=self.device)
            for k in list(sd.keys()):
                v = sd[k]
                if v.is_floating_point() and v.dtype != torch.float32:
                    sd[k] = v.float()
            model.load_state_dict(sd, strict=False, assign=True)
            del sd
            model = model.to(self.device).eval()

        refs = manifest.get("references") or {}
        self.ref_cache.clear()
        target_rms = 0.1
        with torch.inference_mode():
            for style, rinfo in refs.items():
                if not isinstance(rinfo, dict):
                    continue
                rwav_path = model_dir / str(rinfo.get("wav", ""))
                if not rwav_path.is_file():
                    continue
                rw, rsr = _load_wav_mono_f32(rwav_path)
                if rsr > 0 and rsr != TARGET_SR and rw.size > 16:
                    new_n = max(16, int(round(rw.size * float(TARGET_SR) / float(rsr))))
                    x_old = np.linspace(0.0, 1.0, rw.size, dtype=np.float32)
                    x_new = np.linspace(0.0, 1.0, new_n, dtype=np.float32)
                    rw = np.interp(x_new, x_old, rw).astype(np.float32)
                if rw.size < TARGET_SR // 2:
                    continue
                rt = torch.from_numpy(rw).unsqueeze(0).to(self.device)
                rms_t = torch.sqrt(torch.mean(torch.square(rt)))
                rms = float(rms_t.item())
                if rms < target_rms:
                    rt = rt * target_rms / (rms_t + 1e-8)
                rtxt = str(rinfo.get("text", "")).strip()
                if rtxt and not rtxt.endswith((".", "!", "?")):
                    rtxt += "."
                if rtxt:
                    rtxt = rtxt + "  "
                ref_len = int(rt.shape[-1] // 256)
                self.ref_cache[str(style)] = {
                    "audio": rt,
                    "len": ref_len,
                    "text": rtxt,
                    "text_bytes": max(1, len(rtxt.encode("utf-8"))),
                    "rms": rms,
                }

        if not self.ref_cache:
            self.active_model = None
            self.active_pet = ""
            self.active_manifest = {}
            self.active_model_dir = None
            return False
        self.active_model = model
        self.active_pet = pid
        self.active_manifest = manifest
        self.active_model_dir = model_dir
        return True

    def synthesize(self, pet_id: str, text: str, emotion: str = "observando", delivery: str = "normal") -> dict:
        if not self._ensure_pet(pet_id):
            return {"ok": False, "error": f"voice_not_found:{pet_id}"}
        clean = normalize_ptbr_text(text)
        if not clean:
            return {"ok": False, "error": "empty_text"}
        style = pick_ref_style(emotion, delivery)
        ref = self.ref_cache.get(style) or self.ref_cache.get("normal") or next(iter(self.ref_cache.values()), None)
        if ref is None:
            return {"ok": False, "error": "missing_reference"}

        infer_cfg = self.active_manifest.get("default_infer") or {}
        nfe_step = min(36, max(24, int(infer_cfg.get("nfe_step", 32))))
        cfg_strength = float(infer_cfg.get("cfg_strength", 2.0))
        sway = float(infer_cfg.get("sway_sampling_coef", -1.0))
        speed = float(infer_cfg.get("speed", 1.0))
        d_mode = str(delivery or "normal").strip().lower()
        if d_mode == "whisper":
            speed *= 0.96
        elif d_mode == "shout":
            speed *= 1.03

        import torch
        from f5_tts.model.utils import convert_char_to_pinyin

        t0 = time.perf_counter()
        chunks = _split_chunks(clean, max_chars=165)
        waves: list[np.ndarray] = []
        ref_audio = ref["audio"]
        ref_len = ref["len"]
        ref_text = ref["text"]
        ref_bytes = ref["text_bytes"]
        ref_rms = float(ref.get("rms", 0.1))
        target_rms = 0.1
        gap = np.zeros(int(TARGET_SR * 0.06), dtype=np.float32)

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with torch.inference_mode():
                for part in chunks:
                    part = str(part or "").strip()
                    if not part:
                        continue
                    gen_bytes = max(1, len(part.encode("utf-8")))
                    local_speed = speed
                    if gen_bytes < 12:
                        local_speed = speed * 0.45
                    elif gen_bytes < 28:
                        local_speed = speed * 0.82
                    final_text = convert_char_to_pinyin([ref_text + part])
                    gen_frames = max(32, int(ref_len / float(ref_bytes) * float(gen_bytes) / max(0.35, local_speed)))
                    duration = ref_len + gen_frames
                    generated, _ = self.active_model.sample(
                        cond=ref_audio,
                        text=final_text,
                        duration=duration,
                        steps=nfe_step,
                        cfg_strength=cfg_strength,
                        sway_sampling_coef=sway,
                    )
                    gen_mel = generated[:, ref_len:, :].to(torch.float32).permute(0, 2, 1)
                    gen_wave = self.vocoder.decode(gen_mel)
                    if ref_rms < target_rms:
                        gen_wave = gen_wave * (ref_rms / target_rms)
                    w = gen_wave.squeeze().detach().cpu().numpy().astype(np.float32)
                    w = np.nan_to_num(w.reshape(-1), nan=0.0, posinf=0.95, neginf=-0.95)
                    if w.size > 0:
                        if waves:
                            waves.append(gap)
                        waves.append(w)

        if not waves:
            return {"ok": False, "error": "empty_wave"}
        arr = np.concatenate(waves)
        peak = float(np.max(np.abs(arr))) if arr.size else 0.0
        if peak > 0.94:
            arr = arr * (0.94 / peak)
        pcm_i16 = np.clip(arr * 32767.0, -32768.0, 32767.0).astype(np.int16)
        b64 = base64.b64encode(pcm_i16.tobytes()).decode("ascii")
        return {
            "ok": True,
            "sr": TARGET_SR,
            "pcm_b64": b64,
            "style": style,
            "normalized_text": clean,
            "gen_ms": int(round((time.perf_counter() - t0) * 1000.0)),
            "nfe_step": nfe_step,
            "device": self.device,
        }


def _emit(obj: dict):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", required=True)
    args = parser.parse_args()
    runner = NeuralVoiceRunner(Path(args.registry))
    _emit({"event": "ready"})
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as exc:
            _emit({"ok": False, "error": f"bad_json:{exc}"})
            continue
        cmd = str(req.get("cmd", "")).strip().lower()
        if cmd == "shutdown":
            _emit({"ok": True, "event": "bye"})
            break
        if cmd == "ping":
            _emit({"ok": True, "active_pet": runner.active_pet, "device": runner.device})
            continue
        if cmd == "warmup":
            try:
                ok = runner._ensure_pet(str(req.get("pet_id", "")))
                _emit({"ok": ok, "active_pet": runner.active_pet, "device": runner.device})
            except Exception as exc:
                _emit({"ok": False, "error": f"warmup_error:{exc}"})
            continue
        if cmd == "synthesize":
            try:
                res = runner.synthesize(
                    pet_id=str(req.get("pet_id", "")),
                    text=str(req.get("text", "")),
                    emotion=str(req.get("emotion", "observando")),
                    delivery=str(req.get("delivery", "normal")),
                )
            except Exception as exc:
                res = {"ok": False, "error": f"synth_error:{exc}"}
            _emit(res)
            continue
        _emit({"ok": False, "error": f"unknown_cmd:{cmd}"})


if __name__ == "__main__":
    main()
