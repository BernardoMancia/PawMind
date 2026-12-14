from __future__ import annotations

import argparse
import copy
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import sys
import time

import numpy as np


REPO_ROOT = Path(__file__).resolve().parent.parent
TRAIN_DIR = REPO_ROOT / "Treinamento de Voz"
DEFAULT_HF_CACHE = TRAIN_DIR / ".hf_cache"
DEFAULT_MODELS_DIR = TRAIN_DIR / "modelos"
TARGET_SR = 24000
BASE_PTBR_REPO = "firstpixel/F5-TTS-pt-br"
BASE_PTBR_FILE = "pt-br/model_last.safetensors"
BASE_VOCAB_REPO = "SWivid/F5-TTS"
BASE_VOCAB_FILE = "F5TTS_Base/vocab.txt"

PROFANITY_PATTERNS = (
    r"\bpinto\b",
    r"\bcaralho\b",
    r"\bporra\b",
    r"\bputa\b",
    r"\bcuzao\b",
    r"\bcuzão\b",
    r"\bchupa\b",
    r"\bbuceta\b",
    r"\bfoder\b",
    r"\bfoda-se\b",
)

EVAL_PROMPTS = {
    "normal": "e aí, tudo bem? eu tô aqui de olho no que você tá fazendo no computador, tranquilo e pronto pra conversar.",
    "triste": "poxa, hoje eu tô meio pra baixo, sem muita energia. acho que eu só queria um carinho e uma pausa.",
    "bravo": "ei, presta atenção! eu já te chamei várias vezes e isso tá me deixando bem incomodado agora.",
    "animado": "uhuu! vamos ligar o jetpack agora e dar um loop incrível pela tela inteira, vai ser demais!",
}

PHONETIC_REPLACEMENTS = (
    (r"\bPawMind\b", "pau máind"),
    (r"\bPetOS\b", "pét ó ésse"),
    (r"\bPawOS\b", "pau ó ésse"),
    (r"\bJetpack\b", "jét péqui"),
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
)


def default_registry_path() -> Path:
    local = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(local) / "PawMind" / "voices" / "neural" / "registry.json"


def _int_to_pt(n: int) -> str:
    try:
        from num2words import num2words
        return str(num2words(int(n), lang="pt_BR"))
    except Exception:
        return str(n)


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


def contains_profanity(text: str) -> bool:
    low = str(text or "").lower()
    return any(re.search(p, low) for p in PROFANITY_PATTERNS)


def decode_and_master_audio(audio_path: Path, target_sr: int = TARGET_SR) -> tuple[np.ndarray, int]:
    import av
    from scipy.signal import butter, sosfiltfilt

    chunks: list[np.ndarray] = []
    with av.open(str(audio_path)) as container:
        stream = next((s for s in container.streams if s.type == "audio"), None)
        if stream is None:
            raise RuntimeError(f"No audio stream in {audio_path}")
        resampler = av.audio.resampler.AudioResampler(format="fltp", layout="mono", rate=target_sr)
        for frame in container.decode(stream):
            for rf in resampler.resample(frame):
                chunks.append(rf.to_ndarray().reshape(-1).astype(np.float32))
        for rf in resampler.resample(None):
            chunks.append(rf.to_ndarray().reshape(-1).astype(np.float32))
    y = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
    if y.size < target_sr:
        raise RuntimeError(f"Audio too short: {y.size / target_sr:.2f}s")
    y = y - float(np.mean(y))
    sos = butter(4, 55.0 / (0.5 * target_sr), btype="highpass", output="sos")
    y = sosfiltfilt(sos, y).astype(np.float32)
    peak = float(np.max(np.abs(y)))
    if peak > 0.98:
        y = np.tanh(y / peak * 1.15).astype(np.float32)
    rms = float(np.sqrt(np.mean(y ** 2))) + 1e-8
    gain = min(0.92 / (float(np.max(np.abs(y))) + 1e-8), 0.11 / rms)
    y = np.clip(y * gain, -0.95, 0.95).astype(np.float32)
    return y, target_sr


def _slice_clip(y: np.ndarray, sr: int, start_s: float, end_s: float) -> np.ndarray:
    i0 = max(0, int(round(start_s * sr)))
    i1 = min(y.size, int(round(end_s * sr)))
    clip = y[i0:i1].copy()
    if clip.size < int(sr * 0.8):
        return np.zeros(0, dtype=np.float32)
    rms = float(np.sqrt(np.mean(clip ** 2))) + 1e-8
    gain = min(0.90 / (float(np.max(np.abs(clip))) + 1e-8), 0.11 / rms)
    clip = np.clip(clip * gain, -0.92, 0.92).astype(np.float32)
    fade = min(int(sr * 0.015), clip.size // 6)
    if fade > 4:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        clip[:fade] *= ramp
        clip[-fade:] *= ramp[::-1]
    return clip


def _auto_segment_audio(audio_path: Path, y: np.ndarray, sr: int) -> tuple[list[dict], dict[str, str]]:
    import torch
    from faster_whisper import WhisperModel

    device = "cuda" if torch.cuda.is_available() else "cpu"
    ctype = "float16" if device == "cuda" else "int8"
    wm = WhisperModel("medium", device=device, compute_type=ctype)
    segs, _ = wm.transcribe(
        str(audio_path),
        language="pt",
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=300),
    )
    items: list[dict] = []
    for idx, s in enumerate(segs):
        txt = normalize_ptbr_text(s.text)
        dur = float(s.end - s.start)
        if dur < 2.2 or dur > 14.5 or not txt or contains_profanity(txt):
            continue
        clip = _slice_clip(y, sr, max(0.0, s.start - 0.06), s.end + 0.08)
        if clip.size == 0:
            continue
        energy = float(np.sqrt(np.mean(clip ** 2)))
        zcr = float(np.mean(np.abs(np.diff(np.signbit(clip)))))
        items.append({
            "id": f"{idx + 1:02d}_auto",
            "start": round(max(0.0, s.start - 0.06), 2),
            "end": round(s.end + 0.08, 2),
            "emotion": "normal",
            "text": txt,
            "energy": energy,
            "zcr": zcr,
            "dur": dur,
        })
    if not items:
        raise RuntimeError("Whisper produced no clean segments.")
    by_dur = sorted(items, key=lambda x: abs(x["dur"] - 8.5))
    by_e = sorted(items, key=lambda x: x["energy"])
    refs = {
        "normal": by_dur[0]["id"],
        "triste": by_e[0]["id"],
        "bravo": by_e[-1]["id"],
        "animado": sorted(items, key=lambda x: x["zcr"], reverse=True)[0]["id"],
    }
    return items, refs


def prepare_dataset(pet_id: str, audio_path: Path, work_dir: Path) -> tuple[list[dict], dict[str, dict]]:
    import soundfile as sf

    clips_dir = work_dir / "clips"
    refs_dir = work_dir / "refs"
    clips_dir.mkdir(parents=True, exist_ok=True)
    refs_dir.mkdir(parents=True, exist_ok=True)
    y, sr = decode_and_master_audio(audio_path, TARGET_SR)
    sf.write(str(work_dir / "master_24k.wav"), y, sr, subtype="PCM_16")

    override_path = work_dir / "segments_override.json"
    if override_path.is_file():
        spec = json.loads(override_path.read_text(encoding="utf-8"))
        raw_segs = list(spec.get("segments", []))
        ref_map = dict(spec.get("references", {}))
    else:
        raw_segs, ref_map = _auto_segment_audio(audio_path, y, sr)

    dataset: list[dict] = []
    by_id: dict[str, dict] = {}
    for seg in raw_segs:
        txt = normalize_ptbr_text(seg["text"])
        if not txt or contains_profanity(txt):
            continue
        clip = _slice_clip(y, sr, float(seg["start"]), float(seg["end"]))
        if clip.size < int(sr * 1.5):
            continue
        wav_path = clips_dir / f"{seg['id']}.wav"
        sf.write(str(wav_path), clip, sr, subtype="PCM_16")
        rec = {
            "id": str(seg["id"]),
            "wav": str(wav_path),
            "text": txt,
            "emotion": str(seg.get("emotion", "normal")),
            "duration": round(clip.size / float(sr), 2),
        }
        dataset.append(rec)
        by_id[rec["id"]] = rec

    references: dict[str, dict] = {}
    for emo in ("normal", "triste", "bravo", "animado"):
        ref_id = ref_map.get(emo)
        rec = by_id.get(ref_id) if ref_id else None
        if rec is None:
            rec = next((d for d in dataset if d["emotion"] == emo), dataset[0])
        dst_wav = refs_dir / f"{emo}.wav"
        rw, rsr = sf.read(rec["wav"], dtype="float32")
        pad = np.zeros(int(rsr * 0.18), dtype=np.float32)
        rw_padded = np.concatenate([rw.reshape(-1), pad])
        sf.write(str(dst_wav), rw_padded, int(rsr), subtype="PCM_16")
        references[emo] = {
            "wav": str(dst_wav),
            "text": rec["text"],
            "source_id": rec["id"],
            "duration": round(rw_padded.size / float(rsr), 2),
        }
    (work_dir / "dataset.json").write_text(
        json.dumps({"pet_id": pet_id, "dataset": dataset, "references": references}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return dataset, references


def build_f5_ptbr_model(device: str):
    import safetensors.torch as st
    from huggingface_hub import hf_hub_download
    from f5_tts.model import CFM, DiT
    from f5_tts.model.utils import get_tokenizer

    vocab_file = hf_hub_download(BASE_VOCAB_REPO, BASE_VOCAB_FILE)
    ckpt_file = hf_hub_download(BASE_PTBR_REPO, BASE_PTBR_FILE)
    vocab_char_map, vocab_size = get_tokenizer(vocab_file, "custom")
    model = CFM(
        transformer=DiT(
            dim=1024,
            depth=22,
            heads=16,
            ff_mult=2,
            text_dim=512,
            text_mask_padding=False,
            conv_layers=4,
            pe_attn_head=1,
            text_num_embeds=vocab_size,
            mel_dim=100,
            checkpoint_activations=True,
        ),
        mel_spec_kwargs=dict(
            n_fft=1024,
            hop_length=256,
            win_length=1024,
            n_mel_channels=100,
            target_sample_rate=TARGET_SR,
            mel_spec_type="vocos",
        ),
        odeint_kwargs=dict(method="euler"),
        vocab_char_map=vocab_char_map,
    )
    sd = st.load_file(ckpt_file)
    missing, unexpected = model.load_state_dict(sd, strict=False)
    if missing or unexpected:
        raise RuntimeError(f"Weight mismatch missing={len(missing)} unexpected={len(unexpected)}")
    model = model.to(device)
    return model, vocab_file, ckpt_file


def _acoustic_fingerprint(wav: np.ndarray, sr: int = TARGET_SR) -> dict:
    import librosa

    y = np.asarray(wav, dtype=np.float32).reshape(-1)
    if y.size < sr // 2:
        return {"f0_med": 0.0, "mfcc": np.zeros(20, dtype=np.float32)}
    y_trim, _ = librosa.effects.trim(y, top_db=28)
    if y_trim.size < sr // 2:
        y_trim = y
    f0 = librosa.yin(y_trim, fmin=60.0, fmax=360.0, sr=sr)
    voiced = f0[(f0 > 65.0) & (f0 < 340.0)]
    f0_med = float(np.median(voiced)) if voiced.size else 0.0
    mfcc = librosa.feature.mfcc(y=y_trim, sr=sr, n_mfcc=20)
    mfcc_vec = np.mean(mfcc, axis=1).astype(np.float32)
    return {"f0_med": f0_med, "mfcc": mfcc_vec}


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < 1e-8 or nb < 1e-8:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def _patch_torchaudio_load():
    import soundfile as sf
    import torch
    import torchaudio

    def _sf_load(uri, *args, **kwargs):
        data, sr = sf.read(str(uri), dtype="float32", always_2d=True)
        return torch.from_numpy(np.ascontiguousarray(data.T)), int(sr)

    torchaudio.load = _sf_load


def evaluate_model_snapshot(
    model,
    vocoder,
    references: dict[str, dict],
    out_dir: Path,
    tag: str,
    device: str,
    nfe_step: int = 28,
) -> dict:
    import soundfile as sf
    import torch
    from f5_tts.infer.utils_infer import infer_process

    _patch_torchaudio_load()

    out_dir.mkdir(parents=True, exist_ok=True)
    was_training = model.training
    model.eval()
    ref_fps: dict[str, dict] = {}
    for emo, info in references.items():
        rw, rsr = sf.read(info["wav"], dtype="float32")
        ref_fps[emo] = _acoustic_fingerprint(rw, rsr)

    scores: dict[str, dict] = {}
    sims: list[float] = []
    f0_diffs: list[float] = []
    with torch.no_grad():
        for emo, prompt in EVAL_PROMPTS.items():
            ref = references[emo]
            t0 = time.perf_counter()
            wav, sr, _ = infer_process(
                ref["wav"],
                ref["text"],
                prompt,
                model,
                vocoder,
                mel_spec_type="vocos",
                nfe_step=nfe_step,
                cfg_strength=2.0,
                sway_sampling_coef=-1.0,
                speed=1.0,
                device=device,
                show_info=lambda *_a, **_k: None,
            )
            dt = time.perf_counter() - t0
            wav_arr = np.asarray(wav, dtype=np.float32).reshape(-1)
            wav_path = out_dir / f"{tag}_{emo}.wav"
            sf.write(str(wav_path), wav_arr, int(sr), subtype="PCM_16")
            fp = _acoustic_fingerprint(wav_arr, int(sr))
            sim = _cosine(fp["mfcc"], ref_fps[emo]["mfcc"])
            f0_diff = abs(fp["f0_med"] - ref_fps[emo]["f0_med"])
            sims.append(sim)
            f0_diffs.append(f0_diff)
            scores[emo] = {
                "wav": str(wav_path),
                "dur_s": round(wav_arr.size / float(sr), 2),
                "gen_s": round(dt, 2),
                "mfcc_sim": round(sim, 4),
                "f0_gen": round(fp["f0_med"], 1),
                "f0_ref": round(ref_fps[emo]["f0_med"], 1),
                "f0_diff_hz": round(f0_diff, 1),
            }
    if was_training:
        model.train()
    return {
        "tag": tag,
        "mean_mfcc_sim": round(float(np.mean(sims)), 4),
        "mean_f0_diff_hz": round(float(np.mean(f0_diffs)), 1),
        "emotions": scores,
    }


def _save_fp16_safetensors(state_dict: dict, path: Path):
    import safetensors.torch as st
    import torch

    fp16_sd = {}
    for k, v in state_dict.items():
        t = v.detach().cpu()
        if t.is_floating_point():
            t = t.to(torch.float16)
        fp16_sd[k] = t.contiguous()
    st.save_file(fp16_sd, str(path))


def update_neural_registry(
    pet_id: str,
    model_dir: Path,
    python_exe: Path,
    hf_cache: Path,
    metadata: dict,
):
    reg_path = default_registry_path()
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if reg_path.is_file():
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["python_exe"] = str(python_exe.resolve())
    data["hf_cache"] = str(hf_cache.resolve())
    voices = data.setdefault("voices", {})
    voices[pet_id.lower()] = {
        "pet_id": pet_id.lower(),
        "engine": "f5_tts_ptbr",
        "model_dir": str(model_dir.resolve()),
        "checkpoint": str((model_dir / "model.safetensors").resolve()),
        "vocab": str((model_dir / "vocab.txt").resolve()),
        "manifest": str((model_dir / "manifest.json").resolve()),
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "metrics": metadata,
    }
    reg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def train_voice(
    pet_id: str,
    audio_path: Path,
    *,
    steps: int = 160,
    lr: float = 1.2e-5,
    batch_size: int = 2,
    grad_accum: int = 2,
    eval_every: int = 40,
    seed: int = 42,
):
    os.environ["HF_HOME"] = str(DEFAULT_HF_CACHE)
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    import soundfile as sf
    import torch
    from f5_tts.infer.utils_infer import load_vocoder

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
    device = "cuda" if torch.cuda.is_available() else "cpu"

    work_dir = TRAIN_DIR / "work" / pet_id
    eval_dir = work_dir / "eval"
    work_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Preparando dataset limpo de {pet_id} ({audio_path.name})...")
    dataset, references = prepare_dataset(pet_id, audio_path, work_dir)
    print(f"      {len(dataset)} clipes limpos prontos | refs: {list(references.keys())}")

    print(f"[2/4] Carregando F5-TTS PT-BR base + Vocos em {device}...")
    model, vocab_file, _ = build_f5_ptbr_model(device)
    vocoder = load_vocoder(vocoder_name="vocos", is_local=False, device=device)

    cached_items: list[tuple[torch.Tensor, int, str]] = []
    model.eval()
    with torch.no_grad():
        for rec in dataset:
            w, sr = sf.read(rec["wav"], dtype="float32")
            wt = torch.from_numpy(w).unsqueeze(0).to(device)
            mel = model.mel_spec(wt).permute(0, 2, 1).squeeze(0).cpu()
            cached_items.append((mel, int(mel.shape[0]), rec["text"]))

    print("[3/4] Avaliando baseline (step 0) em 4 emoções inéditas...")
    eval_reports: list[dict] = []
    base_rep = evaluate_model_snapshot(model, vocoder, references, eval_dir, "step000", device)
    eval_reports.append(base_rep)
    print(f"      step000 -> mfcc_sim={base_rep['mean_mfcc_sim']} f0_diff={base_rep['mean_f0_diff_hz']}Hz")

    ema_state = {k: v.detach().float().cpu().clone() for k, v in model.state_dict().items()}
    best_score = base_rep["mean_mfcc_sim"] - 0.0008 * base_rep["mean_f0_diff_hz"]
    best_step = 0
    best_state = copy.deepcopy(ema_state)
    best_report = base_rep

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01, betas=(0.9, 0.98))
    warmup_steps = max(12, steps // 8)

    def _lr_mult(step_idx: int) -> float:
        if step_idx < warmup_steps:
            return float(step_idx + 1) / float(warmup_steps)
        prog = float(step_idx - warmup_steps) / float(max(1, steps - warmup_steps))
        return 0.12 + 0.88 * 0.5 * (1.0 + math.cos(math.pi * min(1.0, prog)))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, _lr_mult)
    ema_decay = 0.96

    print(f"[4/4] Iniciando fine-tuning na GPU ({steps} passos, lr={lr}, batch={batch_size}x{grad_accum})...")
    model.train()
    t_train = time.perf_counter()
    losses: list[float] = []
    for step in range(1, steps + 1):
        optimizer.zero_grad(set_to_none=True)
        step_loss = 0.0
        for _ in range(grad_accum):
            batch = random.choices(cached_items, k=batch_size)
            max_len = max(b[1] for b in batch)
            mels = torch.zeros((batch_size, max_len, 100), dtype=torch.float32, device=device)
            lens = torch.zeros((batch_size,), dtype=torch.long, device=device)
            texts: list[str] = []
            for bi, (mel, ml, txt) in enumerate(batch):
                mels[bi, :ml] = mel.to(device)
                lens[bi] = ml
                texts.append(txt)
            loss, _, _ = model(mels, texts, lens=lens)
            scaled = loss / float(grad_accum)
            scaled.backward()
            step_loss += float(loss.item()) / float(grad_accum)
        if not math.isfinite(step_loss):
            optimizer.zero_grad(set_to_none=True)
            continue
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        losses.append(step_loss)

        with torch.no_grad():
            cur_sd = model.state_dict()
            for k, v in cur_sd.items():
                vc = v.detach().cpu()
                if vc.is_floating_point():
                    ema_state[k].mul_(ema_decay).add_(vc.float(), alpha=1.0 - ema_decay)
                else:
                    ema_state[k].copy_(vc)

        if step % 20 == 0 or step == 1:
            avg_l = float(np.mean(losses[-20:]))
            cur_lr = scheduler.get_last_lr()[0]
            print(f"      step {step:03d}/{steps:03d} | loss={avg_l:.4f} | lr={cur_lr:.2e} | {time.perf_counter()-t_train:.1f}s")

        if step % eval_every == 0 or step == steps:
            raw_backup = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            model.load_state_dict({k: v.to(device) for k, v in ema_state.items()}, strict=True)
            tag = f"step{step:03d}"
            rep = evaluate_model_snapshot(model, vocoder, references, eval_dir, tag, device)
            eval_reports.append(rep)
            composite = rep["mean_mfcc_sim"] - 0.0008 * rep["mean_f0_diff_hz"]
            print(
                f"      EVAL {tag} -> mfcc_sim={rep['mean_mfcc_sim']} "
                f"f0_diff={rep['mean_f0_diff_hz']}Hz score={composite:.4f}"
            )
            ckpt_snap = work_dir / f"ema_{tag}.safetensors"
            _save_fp16_safetensors(ema_state, ckpt_snap)
            if composite > best_score and step >= 40:
                best_score = composite
                best_step = step
                best_state = {k: v.detach().clone() for k, v in ema_state.items()}
                best_report = rep
            model.load_state_dict({k: v.to(device) for k, v in raw_backup.items()}, strict=True)
            model.train()

    if best_step == 0:
        best_step = steps
        best_state = {k: v.detach().clone() for k, v in ema_state.items()}
        best_report = eval_reports[-1]

    model_dir = DEFAULT_MODELS_DIR / pet_id
    refs_out = model_dir / "refs"
    refs_out.mkdir(parents=True, exist_ok=True)
    _save_fp16_safetensors(best_state, model_dir / "model.safetensors")
    shutil.copy2(vocab_file, model_dir / "vocab.txt")

    manifest_refs: dict[str, dict] = {}
    for emo, info in references.items():
        dst_ref = refs_out / f"{emo}.wav"
        shutil.copy2(info["wav"], dst_ref)
        manifest_refs[emo] = {
            "wav": f"refs/{emo}.wav",
            "text": info["text"],
            "duration": info["duration"],
        }

    manifest = {
        "pet_id": pet_id,
        "engine": "f5_tts_ptbr",
        "architecture": {
            "dim": 1024,
            "depth": 22,
            "heads": 16,
            "ff_mult": 2,
            "text_dim": 512,
            "text_mask_padding": False,
            "conv_layers": 4,
            "pe_attn_head": 1,
            "mel_dim": 100,
            "sample_rate": TARGET_SR,
        },
        "trained_steps": best_step,
        "total_steps": steps,
        "final_loss": round(float(np.mean(losses[-10:])), 4),
        "best_eval": best_report,
        "all_evals": eval_reports,
        "references": manifest_refs,
        "default_infer": {
            "nfe_step": 24,
            "cfg_strength": 2.0,
            "sway_sampling_coef": -1.0,
            "speed": 1.0,
        },
    }
    (model_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    update_neural_registry(
        pet_id,
        model_dir,
        Path(sys.executable),
        DEFAULT_HF_CACHE,
        {
            "best_step": best_step,
            "mean_mfcc_sim": best_report["mean_mfcc_sim"],
            "mean_f0_diff_hz": best_report["mean_f0_diff_hz"],
        },
    )
    print(f"TRAIN_DONE pet={pet_id} best_step={best_step} model_dir={model_dir}")
    print(f"REGISTRY_UPDATED path={default_registry_path()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pet", required=True)
    parser.add_argument("--audio", default="")
    parser.add_argument("--steps", type=int, default=160)
    parser.add_argument("--lr", type=float, default=1.2e-5)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=2)
    parser.add_argument("--eval-every", type=int, default=40)
    args = parser.parse_args()

    pet_id = str(args.pet).strip().lower()
    audio_path = Path(args.audio) if args.audio else None
    if audio_path is None or not audio_path.is_file():
        for ext in (".ogg", ".wav", ".mp3", ".flac", ".m4a"):
            for cand in TRAIN_DIR.glob(f"*{ext}"):
                if cand.stem.strip().lower() == pet_id:
                    audio_path = cand
                    break
            if audio_path and audio_path.is_file():
                break
    if audio_path is None or not audio_path.is_file():
        raise SystemExit(f"Audio not found for pet '{pet_id}' in {TRAIN_DIR}")
    train_voice(
        pet_id,
        audio_path,
        steps=args.steps,
        lr=args.lr,
        batch_size=args.batch_size,
        grad_accum=args.grad_accum,
        eval_every=args.eval_every,
    )


if __name__ == "__main__":
    main()
