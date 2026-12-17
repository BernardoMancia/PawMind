from __future__ import annotations

import copy
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from ..body.desenho_rosto import aparencia_de, aparencia_para_dict
from ..core.care_state import CareState
from ..core.pet_studio import BUILTIN_IDS, list_custom_pets, save_custom_pet
from ..core.progression import ProgressionState
from ..core.unified_backup import apply_brain_files_atomic, export_bundle
from ..log import log
from ..store import write_json


class PersistenceService:
    def __init__(self, app_ref):
        self.app = app_ref
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pawmind-io")
        self.save_inflight = False
        self._plus_lock = threading.Lock()
        self._plus_inflight = False
        self._plus_pending_tasks: list[tuple] | None = None
        self._plus_debounce_timer = None

    def _collect_plus_tasks(self) -> list[tuple]:
        app = self.app
        tasks = [
            (app.pet_paths.care, copy.deepcopy(app.care.snapshot()), None, True, None),
            (app.paths.routine, copy.deepcopy(app.routine), None, True, None),
            (app.paths.plus_prefs, copy.deepcopy(app.plus_prefs), None, True, None),
        ]
        def _snap_owner(path_dst, data_dict, owner_obj):
            if owner_obj is not None:
                owner_obj.dirty = False
            tasks.append((path_dst, copy.deepcopy(data_dict), owner_obj, True, None))

        if getattr(app.progression, "dirty", True):
            _snap_owner(app.progression.path, app.progression.to_dict(), app.progression)
        if getattr(app.cognitive, "dirty", True):
            _snap_owner(app.cognitive.path, app.cognitive.to_dict(), app.cognitive)
        if hasattr(app, "inventory") and getattr(app.inventory, "dirty", False):
            _snap_owner(app.inventory.path, app.inventory.to_dict(), app.inventory)
        if hasattr(app, "shop") and getattr(app.shop, "dirty", False):
            _snap_owner(app.shop.path, app.shop.to_dict(), app.shop)
        if hasattr(app, "self_identity") and getattr(app.self_identity, "dirty", False):
            _snap_owner(app.self_identity.path, app.self_identity.to_dict(), app.self_identity)
        if hasattr(app, "meme_engine") and getattr(app.meme_engine, "dirty", False):
            _snap_owner(app.meme_engine.path, app.meme_engine.to_dict(), app.meme_engine)
        if hasattr(app, "module_forge") and getattr(app.module_forge, "dirty", False):
            _snap_owner(app.module_forge.index_path, {"version": 1, "modules": app.module_forge.modules}, app.module_forge)
        if hasattr(app, "pet_computer_svc"):
            pcs = app.pet_computer_svc
            if pcs.daily_reports.dirty:
                _snap_owner(pcs.daily_reports.path, pcs.daily_reports.to_dict(), pcs.daily_reports)
            if pcs.news_radar.dirty:
                _snap_owner(pcs.news_radar.path, pcs.news_radar.to_dict(), pcs.news_radar)
        return tasks

    def _schedule_plus_flush(self):
        app = self.app
        if getattr(app, "wiping", False):
            return
        try:
            tasks = self._collect_plus_tasks()
        except Exception as err:
            log(f"[plus] erro ao preparar salvamento assíncrono: {err}")
            return
        with self._plus_lock:
            if self._plus_pending_tasks:
                merged = {str(item[0]): item for item in self._plus_pending_tasks}
                for item in tasks:
                    merged[str(item[0])] = item
                self._plus_pending_tasks = list(merged.values())
            else:
                self._plus_pending_tasks = tasks
            if self._plus_inflight:
                return
            self._plus_inflight = True

        def _flush_plus():
            try:
                while True:
                    with self._plus_lock:
                        batch = self._plus_pending_tasks
                        self._plus_pending_tasks = None
                        if batch is None:
                            self._plus_inflight = False
                            return
                    for dst, data, owner, keep_bak, indent in batch:
                        if getattr(app, "wiping", False):
                            with self._plus_lock:
                                self._plus_inflight = False
                                self._plus_pending_tasks = None
                            return
                        try:
                            write_json(dst, data, indent=indent, keep_backup=keep_bak)
                        except Exception as err:
                            if owner is not None:
                                owner.dirty = True
                            log(f"[plus] erro ao salvar assíncrono ({dst}): {err}")
            except Exception:
                with self._plus_lock:
                    self._plus_inflight = False

        try:
            self.executor.submit(_flush_plus)
        except RuntimeError:
            with self._plus_lock:
                self._plus_inflight = False
                self._plus_pending_tasks = None

    def save_plus_state(self, sync: bool = False):
        app = self.app
        if getattr(app, "wiping", False):
            return
        if not sync and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen":
            try:
                from PySide6.QtCore import QTimer

                if self._plus_debounce_timer is None:
                    t = QTimer(app)
                    t.setSingleShot(True)
                    t.timeout.connect(self._schedule_plus_flush)
                    self._plus_debounce_timer = t
                if not self._plus_debounce_timer.isActive():
                    self._plus_debounce_timer.start(1500)
                return
            except Exception:
                self._schedule_plus_flush()
                return
        if self._plus_debounce_timer is not None:
            try:
                self._plus_debounce_timer.stop()
            except Exception:
                pass
        try:
            app.pet_paths.base.mkdir(parents=True, exist_ok=True)
            write_json(app.pet_paths.care, app.care.snapshot())
            app.progression.save()
            app.cognitive.save()
            if hasattr(app, "inventory"):
                app.inventory.save()
            if hasattr(app, "shop"):
                app.shop.save()
            if hasattr(app, "self_identity"):
                app.self_identity.save()
            if hasattr(app, "meme_engine"):
                app.meme_engine.save()
            if hasattr(app, "module_forge"):
                app.module_forge.save()
            if hasattr(app, "pet_computer_svc"):
                app.pet_computer_svc.save()
            write_json(app.paths.routine, app.routine)
            write_json(app.paths.plus_prefs, app.plus_prefs)
        except Exception as err:
            log(f"[plus] erro ao salvar estado extra: {err}")

    def save(self):
        app = self.app
        if app.wiping:
            return
        try:
            app.brain.save(str(app.state_file))
        except Exception as error:
            log(f"[app] não salvou o cérebro: {error}")
        try:
            app.drives.save(app.pet_paths.drives)
        except OSError as error:
            log(f"[app] não salvou a homeostase: {error}")
        app.memory.save()
        app.castigo.salvar()
        try:
            app.conditioning.save()
        except OSError as error:
            log(f"[app] não salvou o condicionamento: {error}")
        try:
            app.protest_ctl.save()
            app.sad.save()
        except OSError as error:
            log(f"[app] não salvou o protesto: {error}")
        self.save_plus_state(sync=True)
        if hasattr(app, "duo") and app.duo.active:
            app.duo.save()
        if app.perms["modo_teste"]:
            sleeping = "  (dormindo)" if app.asleep else ""
            log(f"[homeostase] {app.drives.describe()}{sleeping}")
            log("[condicionamento] " + "  ".join(f"{k} {v:.2f}" for k, v in app.conditioning.V.items()))
            learned = app.brain.learned_summary()
            if learned:
                log("[aprendizado] " + "  ".join(f"{c}->{post} {w:+.3f}" for c, post, w in learned))

    def save_async(self):
        app = self.app
        if app.wiping or self.save_inflight:
            return
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            self.save()
            return
        try:
            tasks = []
            save_brain_bg = bool(getattr(app.brain, "dirty", True) and hasattr(app.brain, "to_state_dict"))
            brain_ref = app.brain if save_brain_bg else None
            brain_dst = str(app.state_file)
            if getattr(app.brain, "dirty", True) and not hasattr(app.brain, "to_state_dict"):
                app.brain.save(brain_dst)
            now_wall = time.time()
            tasks.append((
                app.pet_paths.drives,
                {
                    "energy": float(app.drives.energy),
                    "stimulation": float(app.drives.stimulation),
                    "contact": float(app.drives.contact),
                    "saved_at": now_wall,
                },
                None,
                True,
                None,
            ))
            tasks.append((
                app.memory.prefs_path,
                {
                    "tabela": copy.deepcopy(app.memory.table),
                    "geral": copy.deepcopy(app.memory.totals),
                    "saved_at": now_wall,
                },
                None,
                True,
                1,
            ))
            tasks.append((
                app.castigo.path,
                {
                    "vitorias": dict(app.castigo.vitorias),
                    "rancor": float(app.castigo.rancor),
                    "receio": float(app.castigo.receio),
                },
                None,
                True,
                None,
            ))
            tasks.append((app.conditioning.path, {"V": dict(app.conditioning.V)}, None, True, None))
            tasks.append((
                app.protest.state_path,
                {
                    "grievance": float(app.protest.grievance),
                    "revolutions": int(app.protest.revolutions),
                    "saved_at": now_wall,
                },
                None,
                True,
                None,
            ))
            tasks.append((
                app.sad.state_path,
                {
                    "grievance": float(app.sad.grievance),
                    "revolutions": int(app.sad.revolutions),
                    "saved_at": now_wall,
                },
                None,
                True,
                None,
            ))
            if hasattr(app, "duo") and app.duo.active and app.duo.buddy_id and app.duo.brain is not None and app.duo.drives is not None:
                bp = app.paths.pet(app.duo.buddy_id)
                if getattr(app.duo.brain, "dirty", True) and hasattr(app.duo.brain, "to_state_dict"):
                    app.duo.brain.dirty = False
                    tasks.append((str(bp.nervous), app.duo.brain.to_state_dict(), app.duo.brain, True, None))
                tasks.append((
                    bp.drives,
                    {
                        "energy": float(app.duo.drives.energy),
                        "stimulation": float(app.duo.drives.stimulation),
                        "contact": float(app.duo.drives.contact),
                        "saved_at": now_wall,
                    },
                    None,
                    True,
                    None,
                ))
            tasks.extend(self._collect_plus_tasks())
        except Exception:
            self.save()
            return
        self.save_inflight = True

        def _flush_bg():
            try:
                if brain_ref is not None and not app.wiping:
                    try:
                        brain_ref.dirty = False
                        payload = brain_ref.to_state_dict()
                        write_json(brain_dst, payload, indent=None, keep_backup=True)
                    except Exception as err:
                        brain_ref.dirty = True
                        log(f"[app] erro ao salvar cérebro assíncrono ({brain_dst}): {err}")
                for dst, data, owner, keep_bak, indent in tasks:
                    if app.wiping:
                        return
                    try:
                        write_json(dst, data, indent=indent, keep_backup=keep_bak)
                    except Exception as err:
                        if owner is not None:
                            owner.dirty = True
                        log(f"[app] erro ao salvar assíncrono ({dst}): {err}")
            finally:
                self.save_inflight = False

        try:
            self.executor.submit(_flush_bg)
        except RuntimeError:
            self.save_inflight = False

    def build_unified_bundle(self, scope: str = "full") -> dict:
        app = self.app
        self.save()
        custom_names = app.plus_prefs.get("custom_names") if isinstance(app.plus_prefs.get("custom_names"), dict) else {}
        return export_bundle(
            pet_id=app.pet_id,
            memory_dir=app.pet_paths.base,
            origin="pc",
            pet_definition=app.pet_def,
            appearance=aparencia_para_dict(app.pet.aparencia),
            progression=app.progression.to_dict(),
            care=app.care.snapshot(),
            routine=app.routine,
            custom_pets=list_custom_pets(app.paths.writable_pets) if scope == "full" else {},
            scope=scope,
            custom_name=str(custom_names.get(app.pet_id, "") or ""),
        )

    def restore_unified_bundle(self, bundle: dict):
        app = self.app
        if self._plus_debounce_timer is not None:
            try:
                self._plus_debounce_timer.stop()
            except Exception:
                pass
        try:
            self.executor.submit(lambda: None).result(timeout=5.0)
        except Exception:
            pass
        for cid, cdef in (bundle.get("custom_pets") or {}).items():
            try:
                save_custom_pet(app.paths.writable_pets, cid, cdef)
            except Exception as err:
                log(f"[restore] erro ao salvar pet customizado {cid!r}: {err}")
        target_id = bundle["pet_id"]
        pet_def = bundle.get("pet_definition")
        if isinstance(pet_def, dict) and pet_def.get("nome") and target_id not in BUILTIN_IDS:
            try:
                save_custom_pet(app.paths.writable_pets, target_id, pet_def)
            except Exception:
                pass
        custom_name = str(bundle.get("custom_name") or "").strip()
        if custom_name:
            names_map = app.plus_prefs.setdefault("custom_names", {})
            if isinstance(names_map, dict):
                names_map[target_id] = custom_name[:32]
                write_json(app.paths.plus_prefs, app.plus_prefs)
            if target_id == app.pet_id and hasattr(app, "rename_pet"):
                app.rename_pet(custom_name)
        is_current = target_id == app.pet_id
        target_paths = app.pet_paths if is_current else app.paths.pet(target_id)
        if is_current and hasattr(app, "vector_memory"):
            app.vector_memory.close()
        if bundle.get("brain_files"):
            apply_brain_files_atomic(target_paths.base, bundle["brain_files"], merge=True)
        if bundle.get("appearance"):
            write_json(target_paths.appearance, bundle["appearance"])
            if is_current:
                app.pet.aparencia = aparencia_de(bundle["appearance"])
        if bundle.get("care"):
            write_json(target_paths.care, bundle["care"])
            if is_current:
                app.care = CareState(bundle["care"])
        if bundle.get("progression"):
            prog_obj = ProgressionState(target_paths.progression, raw=bundle["progression"])
            prog_obj.save()
            if is_current:
                app.progression = prog_obj
        if bundle.get("routine"):
            app.routine.update(bundle["routine"])
            write_json(app.paths.routine, app.routine)
        if is_current:
            if hasattr(app, "neural_worker"):
                app.neural_worker.sync_call(lambda: app.brain.load(str(app.state_file)))
            else:
                app.brain.load(str(app.state_file))
            app.drives.load(app.pet_paths.drives, app.prof)
            app.memory.load()
            app.conditioning.load()
            app.protest.load(app.prof)
            app.sad.load(app.prof)
            app.castigo.recarregar()
            app.cognitive.load()
            if hasattr(app, "vector_memory"):
                from ..core.vector_memory import SemanticVectorMemory
                app.vector_memory = SemanticVectorMemory(app.pet_paths.base / "vector_rag.db", max_entries=50000)
                if hasattr(app, "hybrid_cortex"):
                    app.hybrid_cortex.vector_memory = app.vector_memory
                app.cognitive.vector_memories_count = int(app.vector_memory.stats().get("count", 0))
            if hasattr(app, "self_identity"):
                app.self_identity.load()
            if hasattr(app, "meme_engine"):
                app.meme_engine.load()
            if hasattr(app, "module_forge"):
                app.module_forge.load()
                app.cognitive.forged_modules_count = len(app.module_forge.modules)
            if hasattr(app, "inventory"):
                app.inventory.load()
            if hasattr(app, "shop"):
                app.shop.load()
                app.mesa.caderno.set_theme(app.shop.notebook_theme)
                app.pet.has_umbrella = app.shop.has_item("guarda_chuva")
                app.pet.has_scarf = app.shop.has_item("cachecol")
                app.pet.star_fx_enabled = app.shop.has_item("efeito_estelar")
            if hasattr(app, "pet_computer_svc"):
                app.pet_computer_svc.reload_for_pet()
            app.pet.update()

    def shutdown(self):
        if self._plus_debounce_timer is not None:
            try:
                self._plus_debounce_timer.stop()
            except Exception:
                pass
            self._plus_debounce_timer = None
        try:
            self.executor.shutdown(wait=True)
        except Exception:
            pass
