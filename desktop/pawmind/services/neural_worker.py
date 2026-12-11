from __future__ import annotations

import os
import threading
import time
from collections import deque

from ..log import log


class NeuralWorker:
    def __init__(self, brain, name: str = "pawmind-brain", force_async: bool | None = None):
        self._brain = brain
        self._mail_lock = threading.Lock()
        self._wake = threading.Event()
        self._pending: tuple | None = None
        self._call_queue: deque = deque(maxlen=16)
        self._stop = False
        self._thread: threading.Thread | None = None
        self.steps_completed = 0
        self.dropped_jobs = 0
        if force_async is None:
            want_async = os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
        else:
            want_async = bool(force_async)
        self.active = want_async
        if want_async:
            self._thread = threading.Thread(target=self._run, name=name, daemon=True)
            self._thread.start()

    def set_brain(self, brain):
        with self._mail_lock:
            self._brain = brain
            self._pending = None

    def submit(
        self,
        intensities: dict,
        step_ms: int,
        reward: float = 0.0,
        dt: float = 0.1,
        learn_rate: float = 0.0,
    ):
        job = (dict(intensities), int(max(1, min(200, step_ms))), float(reward), float(dt), float(learn_rate))
        if not self.active:
            self._execute(self._brain, job, chunked=False)
            return
        with self._mail_lock:
            if self._pending is not None:
                self.dropped_jobs += 1
            self._pending = job
        self._wake.set()

    def enqueue_call(self, fn, on_done=None):
        if not self.active:
            res = self.sync_call(fn)
            if callable(on_done):
                on_done(res)
            return
        with self._mail_lock:
            self._call_queue.append((fn, on_done))
        self._wake.set()

    def sync_call(self, fn):
        brain = self._brain
        lock = getattr(brain, "_lock", None)
        if lock is not None:
            with lock:
                return fn()
        return fn()

    def stop(self, timeout: float = 1.5):
        self._stop = True
        self.active = False
        with self._mail_lock:
            self._pending = None
            self._call_queue.clear()
        self._wake.set()
        t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=max(0.1, float(timeout)))
        self._thread = None

    def _execute(self, brain, job: tuple, chunked: bool = True):
        if brain is None:
            return
        intensities, step_ms, reward, dt, learn_rate = job
        lock = getattr(brain, "_lock", None)
        if not chunked or step_ms <= 28:
            if lock is not None:
                with lock:
                    brain.stimulate(intensities)
                    brain.step(step_ms)
                    if dt > 0.0:
                        brain.learn(reward, dt, learn_rate)
            else:
                brain.stimulate(intensities)
                brain.step(step_ms)
                if dt > 0.0:
                    brain.learn(reward, dt, learn_rate)
            self.steps_completed += 1
            return

        if lock is not None:
            with lock:
                brain.stimulate(intensities)
        else:
            brain.stimulate(intensities)
        remaining = int(step_ms)
        while remaining > 0 and not self._stop:
            chunk = 24 if remaining > 28 else remaining
            if lock is not None:
                with lock:
                    brain.step(chunk)
            else:
                brain.step(chunk)
            remaining -= chunk
            if remaining > 0 and not self._stop:
                time.sleep(0.0005)
        if dt > 0.0 and not self._stop:
            if lock is not None:
                with lock:
                    brain.learn(reward, dt, learn_rate)
            else:
                brain.learn(reward, dt, learn_rate)
        self.steps_completed += 1

    def _run(self):
        while not self._stop:
            self._wake.wait(timeout=0.5)
            self._wake.clear()
            while not self._stop:
                call_item = None
                job = None
                brain = None
                with self._mail_lock:
                    brain = self._brain
                    if self._call_queue:
                        call_item = self._call_queue.popleft()
                    elif self._pending is not None:
                        job = self._pending
                        self._pending = None
                if call_item is not None:
                    fn, on_done = call_item
                    try:
                        lock = getattr(brain, "_lock", None)
                        if lock is not None:
                            with lock:
                                res = fn()
                        else:
                            res = fn()
                        if callable(on_done):
                            on_done(res)
                    except Exception as exc:
                        log(f"[neural_worker] erro em call_queue: {exc}")
                    continue
                if job is None:
                    break
                try:
                    self._execute(brain, job, chunked=True)
                except Exception as exc:
                    log(f"[neural_worker] erro em step: {exc}")
