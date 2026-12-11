from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import os
import threading

from ..core.ai_chat import DEFAULT_EMBED_MODEL, DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_URL, call_local_freeform_json, fetch_local_embedding
from ..core.expression_planner import ProceduralExpressionComposer, build_free_expression_prompt, parse_unscripted_intent


class HybridCortexService:
    def __init__(
        self,
        *,
        vram_orchestrator=None,
        vector_memory=None,
        self_identity=None,
        module_forge=None,
        meme_engine=None,
        ollama_url: str = DEFAULT_OLLAMA_URL,
        chat_model: str = DEFAULT_OLLAMA_MODEL,
        embed_model: str = DEFAULT_EMBED_MODEL,
        ai_enabled: bool = True,
    ):
        self.vram_orchestrator = vram_orchestrator
        self.vector_memory = vector_memory
        self.self_identity = self_identity
        self.module_forge = module_forge
        self.meme_engine = meme_engine
        self.ollama_url = str(ollama_url or DEFAULT_OLLAMA_URL)
        self.chat_model = str(chat_model or DEFAULT_OLLAMA_MODEL)
        self.embed_model = str(embed_model or DEFAULT_EMBED_MODEL)
        self.ai_enabled = bool(ai_enabled)
        self.composer = ProceduralExpressionComposer()
        self._state_lock = threading.RLock()
        self._busy_lock = threading.Lock()
        self._closed = False
        self._rag_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pawmind-rag")
        self.last_intent: dict = {}

    def shutdown(self, wait: bool = False):
        self._closed = True
        try:
            self._rag_executor.shutdown(wait=bool(wait), cancel_futures=True)
        except Exception:
            pass

    def configure_ai(self, *, enabled: bool, ollama_url: str = "", chat_model: str = ""):
        self.ai_enabled = bool(enabled)
        if ollama_url:
            self.ollama_url = str(ollama_url)
        if chat_model:
            self.chat_model = str(chat_model)

    def embed_text(self, text: str):
        if not self.ai_enabled:
            return None
        return fetch_local_embedding(text, base_url=self.ollama_url, model=self.embed_model, timeout=2.5)

    def remember_semantic(self, text: str, *, kind: str = "episodic", tags: str = "", allow_remote_embed: bool = True) -> int:
        if self._closed or self.vector_memory is None:
            return 0
        use_remote = bool(self.ai_enabled and allow_remote_embed)
        return self.vector_memory.remember(
            text,
            kind=kind,
            tags=tags,
            embed_fn=self.embed_text if use_remote else None,
            model_name=self.embed_model if use_remote else "hash128",
        )

    def remember_semantic_async(self, text: str, *, kind: str = "episodic", tags: str = "", on_done=None) -> bool:
        if self._closed or self.vector_memory is None:
            return False
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            rid = self.remember_semantic(text, kind=kind, tags=tags, allow_remote_embed=False)
            if callable(on_done):
                on_done(rid)
            return True

        def _work():
            if self._closed:
                return
            try:
                rid = self.remember_semantic(text, kind=kind, tags=tags, allow_remote_embed=True)
                if callable(on_done):
                    on_done(rid)
            except Exception:
                pass

        try:
            self._rag_executor.submit(_work)
            return True
        except RuntimeError:
            return False

    def retrieve_semantic(self, query: str, top_k: int = 4, *, allow_remote_embed: bool = True) -> list[dict]:
        if self._closed or self.vector_memory is None:
            return []
        use_remote = bool(self.ai_enabled and allow_remote_embed)
        return self.vector_memory.search(
            query,
            top_k=top_k,
            embed_fn=self.embed_text if use_remote else None,
            model_name=self.embed_model if use_remote else "hash128",
        )

    def generate_free_expression(
        self,
        *,
        pet_name: str,
        pet_id: str = "",
        owner_name: str = "",
        emotion: str = "curioso",
        activity: str = "IDLE",
        user_request: str = "",
        allow_llm: bool = True,
    ) -> dict:
        hour = datetime.now().hour
        query = user_request or f"{activity} {emotion} {owner_name}"
        rag = self.retrieve_semantic(query, top_k=4, allow_remote_embed=allow_llm)
        id_sum = self.self_identity.prompt_summary() if self.self_identity is not None else ""

        if allow_llm and self.ai_enabled:
            with self._state_lock:
                recent_acts = list(self.composer.recent_signatures)
            sys_p, usr_p = build_free_expression_prompt(
                pet_name=pet_name,
                owner_name=owner_name,
                emotion=emotion,
                activity=activity,
                hour=hour,
                identity_summary=id_sum,
                rag_snippets=[str(m.get("text", ""))[:100] for m in rag],
                recent_acts=recent_acts,
                user_request=user_request,
            )
            raw = None
            if self.vram_orchestrator is not None:
                with self.vram_orchestrator.acquire_llm_slot():
                    raw = call_local_freeform_json(
                        sys_p,
                        usr_p,
                        base_url=self.ollama_url,
                        model=self.chat_model,
                        timeout=32.0,
                        max_tokens=420,
                    )
            else:
                raw = call_local_freeform_json(
                    sys_p,
                    usr_p,
                    base_url=self.ollama_url,
                    model=self.chat_model,
                    timeout=32.0,
                    max_tokens=420,
                )
            parsed = parse_unscripted_intent(raw, pet_name=pet_name, fallback_emotion=emotion)
            if parsed is not None:
                if parsed.get("action") == "send_meme" and self.meme_engine is not None and hasattr(self.meme_engine, "create_meme"):
                    parsed["meme_spec"] = self.meme_engine.create_meme(
                        template=str(parsed.get("template", "classic_meme")),
                        title=str(parsed.get("title", f"Meme de {pet_name}")),
                        top=str(parsed.get("top", parsed.get("text", ""))),
                        bottom=str(parsed.get("bottom", "")),
                        sticker=str(parsed.get("sticker", "sparkle")),
                        bars=parsed.get("bars"),
                        emotion=str(parsed.get("emotion", emotion)),
                        pet_name=pet_name,
                        owner_name=owner_name,
                        created_by="llm",
                    )
                with self._state_lock:
                    self.composer.recent_signatures.append(f"{parsed['action']}:{parsed.get('text', '')[:32]}")
                    self.last_intent = parsed
                return parsed

        fallback = self.composer.compose(
            pet_name=pet_name,
            pet_id=pet_id or (getattr(self.meme_engine, "pet_id", "") if self.meme_engine is not None else ""),
            owner_name=owner_name,
            emotion=emotion,
            activity=activity,
            hour=hour,
            self_identity=self.self_identity,
            meme_engine=self.meme_engine,
            rag_memories=rag,
        )
        with self._state_lock:
            self.composer.recent_signatures.append(f"{fallback['action']}:{fallback.get('text', '')[:32]}")
            self.last_intent = fallback
        return fallback

    def forge_autonomous_module(self, *, pet_name: str, goal_hint: str = "", allow_llm: bool = True) -> dict:
        if self.module_forge is None:
            return {"ok": False, "message": "SelfModuleForge indisponível."}
        if allow_llm and self.ai_enabled:
            sys_p = (
                f"Você é o subconsciente programador de {pet_name}. Escreva um pequeno módulo Python de aprendizado "
                "100% seguro obedecendo a sandbox: imports permitidos APENAS math, random, statistics, collections, "
                "datetime, re, json; PROIBIDO while, open, eval, exec, os, sys, subprocess, dunders. "
                "Defina 'class LearnedModule:' com 'def on_tick(self, api):' usando api.get_state/set_state/remember/"
                "propose_speech/propose_meme/propose_music/propose_toy. Responda APENAS JSON com chaves: "
                "slug, title, description, code."
            )
            usr_p = f"Crie um módulo original de aprendizado sobre: {goal_hint or 'padrões de humor, música e criatividade com o humano'}."
            raw = None
            if self.vram_orchestrator is not None:
                with self.vram_orchestrator.acquire_llm_slot():
                    raw = call_local_freeform_json(
                        sys_p,
                        usr_p,
                        base_url=self.ollama_url,
                        model=self.chat_model,
                        timeout=35.0,
                        max_tokens=520,
                        temperature=0.65,
                    )
            else:
                raw = call_local_freeform_json(sys_p, usr_p, base_url=self.ollama_url, model=self.chat_model, timeout=35.0, max_tokens=520, temperature=0.65)
            if isinstance(raw, dict) and raw.get("code"):
                res = self.module_forge.forge_from_code(
                    slug=str(raw.get("slug") or "qwen_mod"),
                    title=str(raw.get("title") or "Módulo Criado pelo Pet"),
                    description=str(raw.get("description") or "Criado autonomamente via Córtex Híbrido."),
                    code=str(raw.get("code")),
                    origin="qwen3",
                )
                if res.get("ok"):
                    return res
        return self.module_forge.forge_offline_combinatorial(goal_hint=goal_hint)

    def generate_free_expression_async(self, callback, **kwargs) -> bool:
        if not self._busy_lock.acquire(blocking=False):
            return False

        def _job():
            try:
                intent = self.generate_free_expression(**kwargs)
                if callable(callback):
                    callback(intent)
            finally:
                self._busy_lock.release()

        try:
            threading.Thread(target=_job, name="PawMindFreeExpr", daemon=True).start()
            return True
        except Exception:
            self._busy_lock.release()
            return False
