from __future__ import annotations

import threading
import time
import urllib.error
import uuid
from pathlib import Path

from PySide6.QtWidgets import QApplication

from pawmind.body import pet_art
from pawmind.core import ai_chat
from pawmind.core.cuda_brain_backend import CUDABrainBackend
from pawmind.core.nervous_system import LIFBrain
from pawmind.core.vector_memory import SemanticVectorMemory
from pawmind.plataforma.single_instance import SingleInstanceGuard
from pawmind.services.hybrid_cortex import HybridCortexService
from pawmind.services.neural_worker import NeuralWorker
from pawmind.services.vram_orchestrator import VRAMOrchestrator


def _qapp():
    return QApplication.instance() or QApplication([])


def test_lif_brain_fast_step_and_lockfree_snapshots():
    brain = LIFBrain(seed=7, scale_profile="pc")
    brain.stimulate({"CARESS": 0.9, "PLAY_RUSH": 0.8, "BOND_WARMTH": 0.85})
    for _ in range(4):
        brain.step(100)
    mot = brain.motor_activity()
    rates = brain.pool_rates()
    nm = brain.neuromodulator_rates()
    assert "CHEER" in mot and mot["CHEER"] >= 0.0
    assert "DOPAMINE" in rates and nm["DOPAMINE"] >= 0.0
    assert nm["OXYTOCIN"] > 0.5
    t0 = time.perf_counter()
    for _ in range(500):
        _ = brain.motor_activity()
        _ = brain.pool_rates()
        _ = brain.neuromodulator_rates()
    read_ms = (time.perf_counter() - t0) * 1000.0
    assert read_ms < 50.0


def test_neural_worker_chunked_execution_and_enqueue_call():
    brain = LIFBrain(seed=11, scale_profile="android")
    nw = NeuralWorker(brain, force_async=True)
    called = threading.Event()
    result_box = []
    try:
        nw.submit({"CARESS": 0.9, "WORK": 0.8}, 120, 0.5, 0.12, 0.01)
        nw.enqueue_call(lambda: brain.brain_stats()["neurons"], on_done=lambda r: (result_box.append(r), called.set()))
        assert called.wait(timeout=3.0) is True
        assert result_box and result_box[0] == brain.N
        deadline = time.monotonic() + 3.0
        while nw.steps_completed == 0 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert nw.steps_completed >= 1
    finally:
        nw.stop(timeout=2.0)


def test_vram_orchestrator_evaluate_async_is_nonblocking():
    brain = LIFBrain(seed=7, scale_profile="android_low")
    backend = CUDABrainBackend(brain)
    done = threading.Event()

    def slow_tel():
        time.sleep(0.08)
        return {"available": False, "free_mb": 0.0, "total_mb": 0.0, "used_mb": 0.0, "gpu_util_pct": 0.0}

    orch = VRAMOrchestrator(backend, telemetry_fn=slow_tel, probe_fn=lambda: {"cuda_ready": False})
    t0 = time.perf_counter()
    started = orch.evaluate_async(fullscreen=False, activity="IDLE", on_done=lambda _s: done.set())
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert started is True
    assert elapsed_ms < 25.0
    assert orch.evaluate_async(fullscreen=False, activity="IDLE") is False
    assert done.wait(timeout=2.0) is True
    snap = orch.snapshot_fast()
    assert snap["mode"] == "CPU_FALLBACK"


def test_ollama_circuit_breaker_avoids_repeated_blocking_calls(monkeypatch):
    calls = []
    base = "http://127.0.0.1:19999"
    ai_chat.reset_ollama_circuit_breaker(base)

    def fake_urlopen(_req, timeout=2.0):
        calls.append(timeout)
        raise urllib.error.URLError(ConnectionRefusedError("refused"))

    monkeypatch.setattr(ai_chat.urllib.request, "urlopen", fake_urlopen)
    r1 = ai_chat.fetch_local_embedding("teste rapido", base_url=base, timeout=1.5)
    assert r1 is None
    assert len(calls) == 1
    t0 = time.perf_counter()
    r2 = ai_chat.fetch_local_embedding("segundo teste", base_url=base, timeout=1.5)
    r3 = ai_chat.call_local_freeform_json("sys", "usr", base_url=base, timeout=4.0)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert r2 is None and r3 is None
    assert len(calls) == 1
    assert dt_ms < 10.0
    ai_chat.reset_ollama_circuit_breaker(base)


def test_hybrid_cortex_remember_semantic_async_nonblocking(tmp_path: Path):
    vm = SemanticVectorMemory(tmp_path / "rag.db")
    hc = HybridCortexService(vector_memory=vm, ai_enabled=False)
    try:
        got = []
        assert hc.remember_semantic_async("memoria rapida sem travar", kind="chat", tags="perf", on_done=lambda rid: got.append(rid)) is True
        hits = hc.retrieve_semantic("memoria rapida", top_k=2, allow_remote_embed=False)
        assert hits and "memoria rapida" in hits[0]["text"]
    finally:
        hc.shutdown()
        vm.close()


def test_rig_parts_prescaled_bounded_dimensions():
    _qapp()
    pet_art.clear_cache()
    art_dir = Path(__file__).resolve().parents[1] / "assets" / "art"
    for pid in ("palacio", "lupy", "dokkie", "delphy", "luke"):
        parts = pet_art.load_rig_parts(pid, art_dir=art_dir)
        assert "head" in parts and "torso" in parts
        assert parts["head"].width() <= 200 and parts["head"].height() <= 200
        assert parts["torso"].width() <= 160 and parts["torso"].height() <= 160


def test_single_instance_guard_blocks_duplicate_and_notifies_primary():
    app = _qapp()
    key = f"PawMindTestGuard_{uuid.uuid4().hex[:12]}"
    g1 = SingleInstanceGuard(key)
    g2 = SingleInstanceGuard(key)
    pinged = []
    g1.set_activate_callback(lambda: pinged.append(True))
    res_box: list[bool] = []
    try:
        assert g1.try_acquire() is True

        def _probe():
            res_box.append(bool(g2.try_acquire(timeout_ms=400)))

        t = threading.Thread(target=_probe, daemon=True)
        t.start()
        deadline = time.monotonic() + 2.0
        while (t.is_alive() or not pinged) and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        t.join(timeout=1.0)
        assert res_box == [False]
        assert len(pinged) == 1
    finally:
        g2.release()
        g1.release()
