from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pawmind.services import voice_engine as ve
from pawmind.services import voice_neural_client as vnc
from pawmind.services import voice_neural_worker as vnw


def test_ptbr_phonetic_normalizer_and_emotion_routing():
    txt = vnw.normalize_ptbr_text("PawMind v1.6.5: Dokkie Jetpack 🚀 85% em 14:30 por R$ 12,50 e 23°C na GPU!!")
    assert "pau máind" in txt
    assert "dóki" in txt
    assert "jét péqui" in txt
    assert "oitenta e cinco por cento" in txt
    assert "quatorze horas e trinta" in txt
    assert "doze reais e cinquenta centavos" in txt
    assert "vinte e três graus" in txt
    assert "gê pê u" in txt
    assert "🚀" not in txt
    assert "!!" not in txt
    assert txt == txt.lower()

    assert vnw.pick_ref_style("observando", "normal") == "normal"
    assert vnw.pick_ref_style("triste", "normal") == "triste"
    assert vnw.pick_ref_style("dormindo", "normal") == "triste"
    assert vnw.pick_ref_style("bravo", "normal") == "bravo"
    assert vnw.pick_ref_style("empolgado", "normal") == "animado"
    assert vnw.pick_ref_style("feliz", "whisper") == "triste"
    assert vnw.pick_ref_style("observando", "shout") == "bravo"


def test_preserve_trained_voice_keeps_authentic_pitch_and_length():
    sr = 24000
    t = np.linspace(0.0, 0.5, sr // 2, endpoint=False, dtype=np.float32)
    wave = (np.sin(2.0 * np.pi * 140.0 * t) * 16000.0).astype(np.int16)

    out_norm, out_sr = ve.apply_emotion_dsp(
        wave,
        sr,
        emotion="empolgado",
        delivery="normal",
        pet_id="dokkie",
        preserve_trained_voice=True,
    )
    assert out_sr == sr
    assert out_norm.size == wave.size

    out_whisp, _ = ve.apply_emotion_dsp(
        wave,
        sr,
        emotion="envergonhado",
        delivery="whisper",
        pet_id="dokkie",
        preserve_trained_voice=True,
    )
    assert out_whisp.size == wave.size
    assert float(np.sqrt(np.mean(out_whisp.astype(np.float32) ** 2))) < float(np.sqrt(np.mean(out_norm.astype(np.float32) ** 2)))


def test_pet_voice_engine_uses_trained_neural_voice_and_falls_back(monkeypatch):
    fake_pcm = (np.ones(4800, dtype=np.int16) * 4000)
    calls: list[tuple[str, str, str, str, bool]] = []
    stopped = {"n": 0}

    def _fake_has(pet_id: str) -> bool:
        return str(pet_id).lower() == "dokkie"

    def _fake_info(pet_id: str):
        if str(pet_id).lower() == "dokkie":
            return {"pet_id": "dokkie", "engine": "f5_tts_ptbr"}
        return None

    def _fake_synth(text: str, *, pet_id: str, emotion: str = "observando", delivery: str = "normal", wait_if_warming: bool = False):
        calls.append((pet_id, text, emotion, delivery, bool(wait_if_warming)))
        return fake_pcm.copy(), 24000

    def _fake_stop():
        stopped["n"] += 1

    monkeypatch.setattr(ve, "has_trained_voice", _fake_has)
    monkeypatch.setattr(ve, "trained_voice_info", _fake_info)
    monkeypatch.setattr(ve, "synthesize_neural_character_pcm", _fake_synth)
    monkeypatch.setattr(ve, "stop_neural_voice_worker", _fake_stop)

    eng = ve.PetVoiceEngine(pet_id="dokkie", engine_preference="neural", enabled=True)
    pcm, sr, used = eng.synthesize("Olá mundo!", emotion="feliz", delivery="normal")
    assert used == "neural"
    assert sr == 24000
    assert pcm.size == fake_pcm.size
    assert calls and calls[0][0] == "dokkie" and calls[0][4] is True
    st = eng.status()
    assert st["neural_voice_ready"] is True
    eng.stop()
    assert stopped["n"] >= 1

    eng_auto = ve.PetVoiceEngine(pet_id="dokkie", engine_preference="auto", enabled=True)
    eng_auto._offscreen = False
    pcm2, sr2, used2 = eng_auto.synthesize("Teste automático sem bot!", emotion="observando", delivery="normal")
    assert used2 == "neural"
    assert sr2 == 24000
    assert pcm2.size == fake_pcm.size
    assert calls[-1][4] is True
    eng_auto.stop()

    other = ve.PetVoiceEngine(pet_id="palacio", engine_preference="neural", enabled=True)
    _, _, used_other = other.synthesize("Olá!", emotion="observando", delivery="normal")
    assert used_other != "neural"
    assert other.status()["neural_voice_ready"] is False


def test_gitignore_protects_voice_training_folder():
    gi = (ROOT.parent / ".gitignore").read_text(encoding="utf-8")
    assert "Treinamento de Voz/" in gi
    assert vnc.default_neural_registry_path().name == "registry.json"


def test_ptbr_normalizer_edge_cases_and_long_chunk_split():
    m1 = vnw.normalize_ptbr_text("Custou R$ 10,5 ou R$ 10,50!")
    assert "dez reais e cinquenta centavos" in m1
    d1 = vnw.normalize_ptbr_text("Taxa 10,05 agora..")
    assert "dez vírgula zero cinco" in d1
    assert ".." not in d1
    long_no_punct = " ".join(["palavra"] * 40)
    chunks = vnw._split_chunks(long_no_punct, max_chars=165)
    assert len(chunks) >= 2
    assert all(len(c) <= 165 for c in chunks)


def test_trained_voice_info_uses_registry_cache(tmp_path, monkeypatch):
    reg_path = vnc.default_neural_registry_path()
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    py_fake = tmp_path / "python.exe"
    py_fake.write_bytes(b"")
    ckpt = tmp_path / "model.safetensors"
    vocab = tmp_path / "vocab.txt"
    manifest = tmp_path / "manifest.json"
    for p in (ckpt, vocab, manifest):
        p.write_text("x", encoding="utf-8")
    import json
    reg_path.write_text(json.dumps({
        "python_exe": str(py_fake),
        "voices": {"dokkie": {"pet_id": "dokkie", "checkpoint": str(ckpt), "vocab": str(vocab), "manifest": str(manifest)}},
    }), encoding="utf-8")
    vnc.invalidate_neural_registry_cache()
    calls = {"n": 0}
    orig_read = Path.read_text

    def _counting_read(self, *a, **kw):
        if self.name == "registry.json":
            calls["n"] += 1
        return orig_read(self, *a, **kw)

    monkeypatch.setattr(Path, "read_text", _counting_read)
    assert vnc.trained_voice_info("dokkie") is not None
    assert vnc.trained_voice_info("dokkie") is not None
    assert calls["n"] == 1
    vnc.invalidate_neural_registry_cache()


def test_voice_engine_queue_preemption_warming_cap_and_disable(monkeypatch):
    fake_pcm = (np.ones(2400, dtype=np.int16) * 1000)
    monkeypatch.setattr(ve, "has_trained_voice", lambda pid: str(pid).lower() == "dokkie")
    monkeypatch.setattr(ve, "neural_voice_runtime_state", lambda pid: {"warm": False, "warming": True, "last_error": ""})
    warmed = []
    monkeypatch.setattr(ve, "warmup_neural_voice_async", lambda pid: warmed.append(pid))
    monkeypatch.setattr(ve, "stop_neural_voice_worker", lambda: None)

    eng = ve.PetVoiceEngine(pet_id="dokkie", engine_preference="auto", enabled=False)
    eng._offscreen = False
    monkeypatch.setattr(eng, "start", lambda: None)
    monkeypatch.setattr(eng, "synthesize", lambda *a, **kw: (fake_pcm, 24000, "neural"))
    eng.configure(enabled=True, engine_preference="auto")
    assert warmed and warmed[-1] == "dokkie"
    assert eng.speak("primeira fala ambiente", priority=False) is True
    assert eng.speak("segunda fala ambiente", priority=False) is False
    assert eng._queued_items == 1
    assert eng.speak("resposta prioritaria", priority=True) is True
    assert eng._queued_items == 1
    assert eng._priority_gen >= 1
    eng.configure(enabled=False)
    assert eng._queued_items == 0
    assert eng._queue.empty()

