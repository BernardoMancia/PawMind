from __future__ import annotations

import os
from pathlib import Path
import random
import sys
import threading
import time

import numpy as np

from ..core.music_composer import MUSIC_STYLES, compose_polyphonic_track, pick_style_for_mood
from ..plataforma.audio_router import play_pcm_winmm, resolve_active_audio_output

SUPPORTED_AUDIO_EXTS = (".mp3", ".wav", ".ogg", ".flac", ".m4a")


def scan_music_folder(folder: Path | str | None, *, limit: int = 400) -> list[Path]:
    if not folder:
        return []
    root = Path(folder)
    if not root.is_dir():
        return []
    found: list[Path] = []
    cap = max(1, int(limit))
    try:
        for p in root.rglob("*"):
            if p.suffix.lower() in SUPPORTED_AUDIO_EXTS and p.is_file():
                found.append(p)
                if len(found) >= cap:
                    break
    except OSError:
        pass
    found.sort()
    return found


class PetMusicPlayer:
    def __init__(
        self,
        *,
        audio_snapshot_fn=None,
        on_playing_changed=None,
        music_folder: str = "",
        preferred_output: str = "",
        volume: float = 0.55,
    ):
        self._audio_snapshot_fn = audio_snapshot_fn
        self._on_playing_changed = on_playing_changed
        self.music_folder = str(music_folder or "")
        self.preferred_output = str(preferred_output or "")
        self.volume = max(0.05, min(1.0, float(volume)))
        self.playing = False
        self.current_title = ""
        self.current_style = ""
        self.current_output = ""
        self.current_kind = "none"
        self._stop_ev = threading.Event()
        self._lock = threading.Lock()
        self._play_gen = 0
        self._thread: threading.Thread | None = None
        self._qt_player = None
        self._qt_out = None
        self._tracks_cache: list[Path] = []
        self._tracks_cache_folder: str = ""
        self._tracks_cache_ts: float = -1e9
        self._scan_inflight = False
        self._offscreen = os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen"

    def set_music_folder(self, folder: str):
        self.music_folder = str(folder or "")
        self.refresh_library()

    def refresh_library(self) -> list[Path]:
        files = scan_music_folder(self.music_folder)
        self._tracks_cache = files
        self._tracks_cache_folder = self.music_folder
        self._tracks_cache_ts = time.monotonic()
        return list(files)

    def _refresh_library_async(self):
        target = self.music_folder
        with self._lock:
            if self._scan_inflight:
                return
            self._scan_inflight = True

        def _bg():
            try:
                files = scan_music_folder(target)
                with self._lock:
                    if self.music_folder == target:
                        self._tracks_cache = files
                        self._tracks_cache_folder = target
                        self._tracks_cache_ts = time.monotonic()
            finally:
                with self._lock:
                    self._scan_inflight = False

        threading.Thread(target=_bg, name="PawMindMusicScan", daemon=True).start()

    def _get_cached_tracks(self, *, allow_async: bool = False) -> list[Path]:
        now = time.monotonic()
        with self._lock:
            fresh = self._tracks_cache_folder == self.music_folder and (now - self._tracks_cache_ts) < 60.0
            snap = list(self._tracks_cache)
        if fresh:
            return snap
        if allow_async:
            self._refresh_library_async()
            return snap
        return self.refresh_library()

    def set_volume(self, volume: float):
        self.volume = max(0.05, min(1.0, float(volume)))
        if self._qt_out is not None:
            try:
                self._qt_out.setVolume(self.volume)
            except Exception:
                pass

    def list_local_tracks(self) -> list[str]:
        return [str(p) for p in self._get_cached_tracks()]

    def _notify(self, active: bool):
        self.playing = bool(active)
        if callable(self._on_playing_changed):
            try:
                self._on_playing_changed(self.playing)
            except Exception:
                pass

    def _release_qt_player(self):
        player = self._qt_player
        out = self._qt_out
        self._qt_player = None
        self._qt_out = None
        if player is not None:
            try:
                player.stop()
                player.setAudioOutput(None)
                player.deleteLater()
            except Exception:
                pass
        if out is not None:
            try:
                out.deleteLater()
            except Exception:
                pass

    def stop(self):
        with self._lock:
            self._play_gen += 1
        self._stop_ev.set()
        self._release_qt_player()
        t = self._thread
        if t is not None and t.is_alive() and threading.current_thread() is not t:
            t.join(timeout=1.5)
        self._thread = None
        self._notify(False)

    def play_composed(
        self,
        *,
        style: str = "",
        mood: str = "feliz",
        bars: int = 4,
        title: str = "",
    ) -> dict:
        self.stop()
        st = pick_style_for_mood(mood, style)
        track = compose_polyphonic_track(style=st, mood=mood, bars=bars, title=title)
        snap = self._audio_snapshot_fn() if callable(self._audio_snapshot_fn) else None
        route = resolve_active_audio_output(
            snap,
            preferred_name=self.preferred_output,
            allow_qt=(sys.platform != "win32"),
        )
        self.current_title = track["title"]
        self.current_style = track["style"]
        self.current_output = route["name"]
        self.current_kind = "composed"
        if self._offscreen:
            return {
                "ok": True,
                "title": track["title"],
                "style": track["style"],
                "style_name": track["style_name"],
                "duration_s": track["duration_s"],
                "output": route["name"],
                "notes": track["notes"],
            }
        ev = threading.Event()
        with self._lock:
            self._stop_ev = ev
            self._play_gen += 1
            gen = self._play_gen
        pcm = track["pcm_i16"]
        sr = int(track["sample_rate"])
        self._thread = threading.Thread(
            target=self._play_pcm_worker,
            args=(pcm, sr, route, gen, ev),
            name="PawMindMusicSynth",
            daemon=True,
        )
        self._thread.start()
        return {
            "ok": True,
            "title": track["title"],
            "style": track["style"],
            "style_name": track["style_name"],
            "duration_s": track["duration_s"],
            "output": route["name"],
            "notes": track["notes"],
        }

    def play_local_file(self, path: str | Path | None = None) -> dict:
        target: Path | None = None
        if path:
            cand = Path(path)
            if cand.is_file() and cand.suffix.lower() in SUPPORTED_AUDIO_EXTS:
                target = cand
        else:
            files = self._get_cached_tracks()
            if files:
                target = random.choice(files)
        if target is None:
            return {"ok": False, "message": "Nenhuma música encontrada na pasta configurada."}
        self.stop()
        with self._lock:
            self._play_gen += 1
            gen = self._play_gen
        snap = self._audio_snapshot_fn() if callable(self._audio_snapshot_fn) else None
        route = resolve_active_audio_output(
            snap,
            preferred_name=self.preferred_output,
            allow_qt=True,
        )
        self.current_title = target.stem
        self.current_style = "local"
        self.current_output = route["name"]
        self.current_kind = "local_file"
        if self._offscreen:
            return {"ok": True, "title": target.stem, "path": str(target), "output": route["name"]}
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer

            dev = route.get("qt_device")
            if dev is None or dev.isNull():
                dev = QMediaDevices.defaultAudioOutput()
            self._qt_out = QAudioOutput(dev)
            self._qt_out.setVolume(self.volume)
            player = QMediaPlayer()
            self._qt_player = player
            player.setAudioOutput(self._qt_out)

            def _on_status(st, my_gen=gen):
                if st in (QMediaPlayer.EndOfMedia, QMediaPlayer.InvalidMedia):
                    with self._lock:
                        still_mine = (self._play_gen == my_gen)
                    if still_mine:
                        self._notify(False)

            def _on_state(st, my_gen=gen):
                if st == QMediaPlayer.StoppedState:
                    with self._lock:
                        still_mine = (self._play_gen == my_gen)
                    if still_mine and self.playing:
                        self._notify(False)

            player.mediaStatusChanged.connect(_on_status)
            player.playbackStateChanged.connect(_on_state)
            player.setSource(QUrl.fromLocalFile(str(target)))
            player.play()
            self._notify(True)
            return {"ok": True, "title": target.stem, "path": str(target), "output": route["name"]}
        except Exception as err:
            self._release_qt_player()
            return {"ok": False, "message": f"Erro ao tocar música: {err}"}

    def _play_pcm_worker(self, pcm_i16: np.ndarray, sample_rate: int, route, gen: int = 0, stop_ev: threading.Event | None = None):
        ev = stop_ev if stop_ev is not None else self._stop_ev
        self._notify(True)
        try:
            arr = np.clip(pcm_i16.astype(np.float32) * self.volume, -32768.0, 32767.0).astype(np.int16)
            if sys.platform == "win32":
                dev_name = str(route.get("name", "")) if isinstance(route, dict) else ""
                use_default = bool(route.get("is_default", True)) if isinstance(route, dict) else True
                play_pcm_winmm(
                    arr,
                    sample_rate,
                    device_name=dev_name,
                    use_default=use_default,
                    stop_events=ev,
                )
                return

            from PySide6.QtCore import QBuffer, QByteArray, QIODevice
            from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices

            qt_device = route.get("qt_device") if isinstance(route, dict) else route
            dev = qt_device if (qt_device is not None and not qt_device.isNull()) else QMediaDevices.defaultAudioOutput()
            if dev is None or dev.isNull():
                return
            fmt = QAudioFormat()
            fmt.setSampleRate(int(sample_rate))
            fmt.setChannelCount(1)
            fmt.setSampleFormat(QAudioFormat.Int16)
            if not dev.isFormatSupported(fmt):
                pref = dev.preferredFormat()
                t_sr = int(pref.sampleRate()) if pref.sampleRate() > 0 else int(sample_rate)
                t_ch = max(1, min(2, int(pref.channelCount())))
                if t_sr != int(sample_rate) and arr.size > 16:
                    x_old = np.linspace(0.0, 1.0, arr.size, dtype=np.float32)
                    x_new = np.linspace(0.0, 1.0, int(round(arr.size * t_sr / float(sample_rate))), dtype=np.float32)
                    arr = np.interp(x_new, x_old, arr.astype(np.float32)).astype(np.int16)
                    sample_rate = t_sr
                if t_ch == 2:
                    arr = np.repeat(arr[:, None], 2, axis=1).reshape(-1)
                fmt.setSampleRate(int(sample_rate))
                fmt.setChannelCount(t_ch)
                fmt.setSampleFormat(QAudioFormat.Int16)
            buf = QBuffer()
            buf.setData(QByteArray(arr.tobytes()))
            buf.open(QIODevice.ReadOnly)
            sink = QAudioSink(dev, fmt)
            sink.start(buf)
            dur_s = max(0.2, arr.size / float(max(1, sample_rate * fmt.channelCount())))
            deadline = time.monotonic() + dur_s + 0.35
            while time.monotonic() < deadline and not ev.is_set():
                if buf.atEnd():
                    time.sleep(0.08)
                    break
                time.sleep(0.04)
            sink.stop()
            buf.close()
        except Exception:
            pass
        finally:
            with self._lock:
                still_mine = (gen == 0 or self._play_gen == gen)
            if still_mine:
                self._notify(False)

    def status(self) -> dict:
        return {
            "playing": self.playing,
            "title": self.current_title,
            "style": self.current_style,
            "kind": self.current_kind,
            "output": self.current_output,
            "music_folder": self.music_folder,
            "local_tracks_count": len(self._get_cached_tracks(allow_async=True)),
            "styles": {k: v["nome"] for k, v in MUSIC_STYLES.items()},
            "volume": round(self.volume, 2),
        }
