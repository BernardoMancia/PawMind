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
    (r"\bJetpack\b", "jét péqui"),
    (r"\bAfterburner\b", "áfter bârner"),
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
    try:
        from num2words import num2words
        return str(num2words(val, lang="pt_BR"))
    except Exception:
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
        cents = int(m.group(2)) if m.group(2) else 0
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
    s = re.sub(
        r"\b(\d+),(\d+)\b",
        lambda m: f"{_int_to_pt(int(m.group(1)))} vírgula {_int_to_pt(int(m.group(2)))}",
        s,
    )
    s = re.sub(r"\b(\d+)\b", lambda m: _int_to_pt(int(m.group(1))), s)
    s = s.lower()
    s = re.sub(r"[^a-zàáâãéêíóôõúç0-9\s.,!?;:\-']", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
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


def _patch_torchaudio_load():
    import soundfile as sf
    import torch
    import torchaudio

    def _sf_load(uri, *args, **kwargs):
        data, sr = sf.read(str(uri), dtype="float32", always_2d=True)
        return torch.from_numpy(np.ascontiguousarray(data.T)), int(sr)

    torchaudio.load = _sf_load


class NeuralVoiceRunner:
    def __init__(self, registry_path: Path):
        self.registry_path = Path(registry_path)
        self.device = "cpu"
        self.vocoder = None
        self.active_pet = ""
        self.active_model = None
        self.active_manifest: dict = {}
        self.active_model_dir: Path | None = None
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
            vocos_dir = Path(hf_cache) / "hub" / "models--charactr--vocos-mel-24khz"
            if vocos_dir.is_dir():
                os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
        import torch
        from f5_tts.infer.utils_infer import load_vocoder

        _patch_torchaudio_load()
        if torch.cuda.is_available():
            self.device = "cuda"
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
        else:
            self.device = "cpu"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.vocoder = load_vocoder(vocoder_name="vocos", is_local=False, device=self.device)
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
        from f5_tts.model import CFM, DiT
        from f5_tts.model.utils import get_tokenizer

        if self.active_model is not None:
            self.active_model = None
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
        sd = st.load_file(str(ckpt_path))
        sd_f32 = {k: (v.float() if v.is_floating_point() else v) for k, v in sd.items()}
        model.load_state_dict(sd_f32, strict=False)
        model = model.to(self.device).eval()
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
        refs = self.active_manifest.get("references") or {}
        ref_info = refs.get(style) or refs.get("normal") or next(iter(refs.values()), None)
        if not isinstance(ref_info, dict) or self.active_model_dir is None:
            return {"ok": False, "error": "missing_reference"}
        ref_wav = self.active_model_dir / str(ref_info["wav"])
        ref_text = str(ref_info.get("text", "")).strip()
        if ref_text and not ref_text.endswith((".", "!", "?")):
            ref_text += "."
        if ref_text:
            ref_text += " "
        infer_cfg = self.active_manifest.get("default_infer") or {}
        nfe_step = int(infer_cfg.get("nfe_step", 24))
        cfg_strength = float(infer_cfg.get("cfg_strength", 2.0))
        sway = float(infer_cfg.get("sway_sampling_coef", -1.0))
        speed = float(infer_cfg.get("speed", 1.0))
        if style == "triste":
            speed *= 0.96
        elif style == "animado":
            speed *= 1.03

        import torch
        from f5_tts.infer.utils_infer import infer_process

        t0 = time.perf_counter()
        with torch.no_grad(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            wav, sr, _ = infer_process(
                str(ref_wav),
                ref_text,
                clean,
                self.active_model,
                self.vocoder,
                mel_spec_type="vocos",
                nfe_step=nfe_step,
                cfg_strength=cfg_strength,
                sway_sampling_coef=sway,
                cross_fade_duration=0.12,
                speed=speed,
                device=self.device,
                show_info=lambda *_a, **_k: None,
            )
        arr = np.nan_to_num(np.asarray(wav, dtype=np.float32).reshape(-1), nan=0.0, posinf=0.95, neginf=-0.95)
        peak = float(np.max(np.abs(arr))) if arr.size else 0.0
        if peak > 0.94:
            arr = arr * (0.94 / peak)
        pcm_i16 = np.clip(arr * 32767.0, -32768.0, 32767.0).astype(np.int16)
        b64 = base64.b64encode(pcm_i16.tobytes()).decode("ascii")
        return {
            "ok": True,
            "sr": int(sr),
            "pcm_b64": b64,
            "style": style,
            "normalized_text": clean,
            "gen_ms": int(round((time.perf_counter() - t0) * 1000.0)),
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
            ok = runner._ensure_pet(str(req.get("pet_id", "")))
            _emit({"ok": ok, "active_pet": runner.active_pet, "device": runner.device})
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
