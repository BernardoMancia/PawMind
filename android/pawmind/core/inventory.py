from __future__ import annotations

from collections import deque
import random
import time
from pathlib import Path

from ..store import read_json, write_json

TOY_CATEGORY_LABELS: dict[str, str] = {
    "todos": "Todos",
    "esporte": "Física & Esporte",
    "acao": "Ação & Velocidade",
    "musica": "Música & Festa",
    "magia": "Criativo & Mágica",
    "tech": "Tech & Arcade",
    "fofo": "Fofo & Relax",
    "essencial": "Essenciais & Cuidado",
}

ITEM_CATALOG: dict[str, dict] = {
    "ball": {
        "nome": "Bolinha de Tênis",
        "categoria": "esporte",
        "starter": True,
        "default_out": True,
        "icone": "ball",
        "descricao": "Bolinha física para chutar, arremessar e brincar de embaixadinha pela tela.",
    },
    "notebook": {
        "nome": "Notebook PawOS",
        "categoria": "essencial",
        "starter": True,
        "default_out": True,
        "icone": "work",
        "descricao": "Computador pessoal do pet com Jornal PT-BR, Saúde, Clima, Cotações, Foco e Estúdio.",
    },
    "jetpack": {
        "nome": "Jetpack Voador",
        "categoria": "essencial",
        "starter": True,
        "default_out": False,
        "icone": "jetpack",
        "descricao": "Propulsores duplos para voar pela tela e cruzar monitores.",
    },
    "laser": {
        "nome": "Ponteiro Laser",
        "categoria": "acao",
        "starter": True,
        "default_out": False,
        "icone": "laser",
        "descricao": "Ponto luminoso perseguível que corre pela tela para o pet caçar.",
    },
    "music_box": {
        "nome": "Caixa de Música",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "musicbox",
        "descricao": "Mini caixa portátil que toca melodias polifônicas compostas pelo pet.",
    },
    "treat": {
        "nome": "Petisco Arremessável",
        "categoria": "essencial",
        "starter": True,
        "default_out": False,
        "icone": "treat",
        "descricao": "Biscoito físico ilimitado para jogar na tela: o pet corre para pegar e comer.",
    },
    "yarn_ball": {
        "nome": "Novelo de Lã Mágico",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "ball",
        "descricao": "Novelo colorido que desenrola fio elástico enquanto o pet persegue e chuta.",
    },
    "bubble_wand": {
        "nome": "Varinha de Bolhas",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Sopra bolhas de sabão iridescentes que você e o pet pulam para estourar.",
    },
    "paper_plane": {
        "nome": "Aviãozinho de Papel",
        "categoria": "acao",
        "starter": True,
        "default_out": False,
        "icone": "jetpack",
        "descricao": "Aviãozinho aerodinâmico que plana fazendo loopings para o pet rebater no ar.",
    },
    "rubber_duck": {
        "nome": "Patinho de Borracha Dev",
        "categoria": "fofo",
        "starter": True,
        "default_out": False,
        "icone": "fun",
        "descricao": "Faz quack sonoro ao apertar e ajuda o pet no rubber-duck debugging!",
    },
    "disco_ball": {
        "nome": "Globo de Festa Neon",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "musicbox",
        "descricao": "Desce do topo projetando feixes neon giratórios para o pet dançar embaixo.",
    },
    "sketchpad": {
        "nome": "Lousa de Desenho",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "studio",
        "descricao": "Mini lousa onde o pet caminha até perto e desenha pixel-arts e rabiscos ao vivo.",
    },
    "trampoline": {
        "nome": "Cama Elástica",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "fun",
        "descricao": "Trampolim elástico no chão para o pet correr, pular e dar mortais 360° no ar.",
    },
    "magic_dice": {
        "nome": "Dado Mágico do Destino",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Dado físico que o pet rola para disparar desafios, fogos, giros e surpresas.",
    },
    "skateboard": {
        "nome": "Skate Turbo",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "speed",
        "descricao": "Skate estiloso com rodinhas giratórias para o pet subir, deslizar e mandar ollies.",
    },
    "frisbee": {
        "nome": "Frisbee Luminoso",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "ball",
        "descricao": "Disco neon flutuante que o pet corre para agarrar no ar e lançar de volta.",
    },
    "beach_ball": {
        "nome": "Bola de Praia Gigante",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "ball",
        "descricao": "Bola leve e colorida de baixa gravidade para embaixadinhas sem deixar cair.",
    },
    "boomerang": {
        "nome": "Bumerangue Curvo",
        "categoria": "acao",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Voa girando em curva elíptica e retorna direto para a patinha do pet.",
    },
    "pogo_stick": {
        "nome": "Pula-Pula Molas",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "speed",
        "descricao": "Pula-pula elástico com mola real que faz o pet quicar alegremente pela tela.",
    },
    "basketball": {
        "nome": "Cesta & Basquete",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "trophy",
        "descricao": "Mini tabela com aro e placar ao vivo: o pet faz arremessos comemorando cada cesta.",
    },
    "rc_car": {
        "nome": "Carrinho Controle Remoto",
        "categoria": "acao",
        "starter": True,
        "default_out": False,
        "icone": "speed",
        "descricao": "Mini carro turbo com faróis neon e faíscas para o pet apostar corrida no chão.",
    },
    "punching_bag": {
        "nome": "João-Bobo Inflável",
        "categoria": "esporte",
        "starter": True,
        "default_out": False,
        "icone": "poke",
        "descricao": "João-bobo com mola pêndulo que balança para frente e trás a cada patadinha.",
    },
    "mini_piano": {
        "nome": "Mini Teclado Sintetizador",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "music",
        "descricao": "Teclado colorido de 8 notas clicáveis onde o pet pula improvisando solos.",
    },
    "drum_kit": {
        "nome": "Bateria Pocket",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "musicbox",
        "descricao": "Mini bateria com bumbo, caixa e prato que vibram e tocam batidas ao vivo.",
    },
    "dj_turntable": {
        "nome": "Pick-up DJ Scratch",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "dance",
        "descricao": "Vitrola neon com disco de vinil giratório para o pet mandar scratch e dançar.",
    },
    "confetti_cannon": {
        "nome": "Canhão de Confete",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "fireworks",
        "descricao": "Canhão festivo que o pet aciona disparando explosões de confete colorido.",
    },
    "karaoke_mic": {
        "nome": "Microfone Karaokê Estelar",
        "categoria": "musica",
        "starter": True,
        "default_out": False,
        "icone": "music",
        "descricao": "Pedestal luminoso com ondas sonoras onde o pet faz shows de karaokê.",
    },
    "magic_wand": {
        "nome": "Varinha Mágica Estelar",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Conjura trilhas de poeira estelar, brilhos arco-íris e mini levitação mágica.",
    },
    "snow_globe": {
        "nome": "Globo de Neve Encantado",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "weather",
        "descricao": "Globo de cristal com nevasca interna que rodopia quando o pet chacoalha.",
    },
    "prism_lamp": {
        "nome": "Lâmpada de Lava Neon",
        "categoria": "fofo",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Lâmpada relaxante com bolhas de lava coloridas que mudam de paleta ao toque.",
    },
    "butterfly_jar": {
        "nome": "Pote de Borboletas",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Solta borboletas cintilantes voando em voltas para o pet saltar atrás delas.",
    },
    "mini_rocket": {
        "nome": "Foguetinho Espacial",
        "categoria": "acao",
        "starter": True,
        "default_out": False,
        "icone": "jetpack",
        "descricao": "Mini foguete em base de lançamento que decola com chama, fumaça e paraquedas.",
    },
    "crystal_ball": {
        "nome": "Bola de Cristal Oráculo",
        "categoria": "magia",
        "starter": True,
        "default_out": False,
        "icone": "portal",
        "descricao": "Esfera mística brilhante onde o pet consulta previsões cômicas do futuro.",
    },
    "fidget_spinner": {
        "nome": "Fidget Spinner Neon",
        "categoria": "tech",
        "starter": True,
        "default_out": False,
        "icone": "roulette",
        "descricao": "Spinner de 3 pontas com física de rotação e rastro luminoso de alta velocidade.",
    },
    "yo_yo": {
        "nome": "Ioiô Luminoso",
        "categoria": "acao",
        "starter": True,
        "default_out": False,
        "icone": "ball",
        "descricao": "Ioiô elástico que faz manobras dorminhoco e volta ao mundo ao comando do pet.",
    },
    "mini_drone": {
        "nome": "Mini Drone Quadricóptero",
        "categoria": "tech",
        "starter": True,
        "default_out": False,
        "icone": "jetpack",
        "descricao": "Drone com hélices girando que sobrevoa a tela, tira fotos com flash e brinca de pega-pega.",
    },
    "plushie": {
        "nome": "Pelúcia Abraçável",
        "categoria": "fofo",
        "starter": True,
        "default_out": False,
        "icone": "caress",
        "descricao": "Pelúcia fofinha que faz squeak carinhoso, solta corações e acalma tristeza.",
    },
    "pizza_box": {
        "nome": "Caixa de Pizza Quentinha",
        "categoria": "fofo",
        "starter": True,
        "default_out": False,
        "icone": "treat",
        "descricao": "Caixa aromática que abre revelando fatias deliciosas e recarrega o bom humor.",
    },
    "mini_arcade": {
        "nome": "Fliperama Mini Retro",
        "categoria": "tech",
        "starter": True,
        "default_out": False,
        "icone": "arcade",
        "descricao": "Cabine arcade retrô iluminada onde o pet joga partidas e bate recordes.",
    },
    "pinwheel": {
        "nome": "Cata-Vento Arco-Íris",
        "categoria": "fofo",
        "starter": True,
        "default_out": False,
        "icone": "sparkles",
        "descricao": "Cata-vento colorido com física de brisa que gira turbo quando o pet passa correndo.",
    },
}

EXTRA_TOY_IDS: tuple[str, ...] = tuple(
    k for k in ITEM_CATALOG if k not in ("ball", "notebook", "jetpack", "laser", "music_box", "treat")
)

ALL_PLAYABLE_TOY_IDS: tuple[str, ...] = tuple(
    k for k in ITEM_CATALOG if k not in ("notebook", "jetpack", "treat")
)

MUSIC_CLASH_TOYS: frozenset[str] = frozenset({
    "music_box",
    "mini_piano",
    "drum_kit",
    "dj_turntable",
    "karaoke_mic",
})

AUTONOMY_MIN_GAP_S = 20.0
BALL_STOW_IDLE_S = 75.0
NOTEBOOK_STOW_IDLE_S = 90.0
TOY_STOW_IDLE_S = 55.0
JETPACK_STOW_IDLE_S = 22.0
LASER_MAX_SESSION_S = 26.0
LASER_COOLDOWN_S = 240.0

_PLAY_ELIGIBLE_MOODS = frozenset({
    "feliz",
    "curioso",
    "contente",
    "empolgado",
    "inspirado",
    "travesso",
    "orgulhoso",
    "apaixonado",
    "observando",
    "entediado",
    "confuso",
    "sarcastico",
    "envergonhado",
})

_JETPACK_MOODS = frozenset({
    "feliz",
    "curioso",
    "contente",
    "empolgado",
    "inspirado",
    "travesso",
    "orgulhoso",
    "apaixonado",
})


class PetInventory:
    def __init__(self, path: Path | None = None, raw: dict | None = None):
        self.path = Path(path) if path is not None else None
        self.items: dict[str, dict] = {}
        self.last_autonomous_at: float = 0.0
        self._laser_cooldown_until: float = 0.0
        self._recent_taken: deque[str] = deque(maxlen=14)
        self.total_auto_actions: int = 0
        self.dirty: bool = False
        self._init_defaults()
        if raw is not None:
            self._load_dict(raw)
        elif self.path is not None:
            self.load()

    def _init_defaults(self):
        self.items = {}
        for item_id, meta in ITEM_CATALOG.items():
            self.items[item_id] = {
                "owned": True,
                "out": bool(meta["default_out"]),
                "locked": False,
                "uses": 0,
                "last_changed": 0.0,
            }

    def _load_dict(self, data: dict):
        if not isinstance(data, dict):
            return
        raw_items = data.get("items")
        if isinstance(raw_items, dict):
            for item_id, meta in ITEM_CATALOG.items():
                rec = raw_items.get(item_id)
                if not isinstance(rec, dict):
                    continue
                raw_lc = rec.get("last_changed")
                try:
                    uses_v = max(0, int(rec.get("uses", 0) or 0))
                except (TypeError, ValueError):
                    uses_v = 0
                try:
                    lc_v = float(raw_lc) if raw_lc is not None else 0.0
                    if not (lc_v == lc_v and abs(lc_v) != float("inf")):
                        lc_v = 0.0
                except (TypeError, ValueError):
                    lc_v = 0.0
                self.items[item_id] = {
                    "owned": True,
                    "out": bool(rec.get("out", meta["default_out"])),
                    "locked": bool(rec.get("locked", False)),
                    "uses": uses_v,
                    "last_changed": lc_v,
                }
        try:
            self.total_auto_actions = max(0, int(data.get("total_auto_actions", 0) or 0))
        except (TypeError, ValueError):
            self.total_auto_actions = 0

    def load(self):
        if self.path is None:
            return
        self._init_defaults()
        data = read_json(self.path, default=None)
        if isinstance(data, dict):
            self._load_dict(data)
        self.dirty = False

    def save(self):
        if self.path is None:
            return
        write_json(self.path, self.to_dict())
        self.dirty = False

    def to_dict(self) -> dict:
        return {
            "version": 3,
            "all_unlocked": True,
            "total_auto_actions": self.total_auto_actions,
            "items": {k: dict(v) for k, v in self.items.items()},
        }

    def is_owned(self, item_id: str) -> bool:
        return item_id in self.items

    def is_out(self, item_id: str) -> bool:
        rec = self.items.get(item_id)
        return bool(rec and rec["out"])

    def is_locked(self, item_id: str) -> bool:
        rec = self.items.get(item_id)
        return bool(rec and rec["locked"])

    def active_toy_ids(self) -> list[str]:
        return [k for k in ALL_PLAYABLE_TOY_IDS if self.is_out(k)]

    def grant(self, item_id: str) -> bool:
        if item_id not in self.items:
            return False
        if not self.items[item_id]["owned"]:
            self.items[item_id]["owned"] = True
            self.dirty = True
            return True
        return False

    def set_locked(self, item_id: str, locked: bool) -> bool:
        if item_id not in self.items:
            return False
        flag = bool(locked)
        if self.items[item_id]["locked"] != flag:
            self.items[item_id]["locked"] = flag
            self.dirty = True
        return flag

    def set_out(self, item_id: str, out: bool, now_wall: float | None = None, auto: bool = False, now_mono: float | None = None) -> bool:
        rec = self.items.get(item_id)
        if rec is None:
            return False
        if auto and rec["locked"]:
            return False
        flag = bool(out)
        ts = round(time.time() if now_wall is None else float(now_wall), 2)
        if rec["out"] != flag:
            rec["out"] = flag
            rec["last_changed"] = ts
            if flag:
                rec["uses"] = int(rec.get("uses", 0)) + 1
                self._recent_taken.append(item_id)
            elif item_id == "laser":
                mono_ref = time.monotonic() if now_mono is None else float(now_mono)
                self._laser_cooldown_until = mono_ref + LASER_COOLDOWN_S
            if auto:
                self.total_auto_actions += 1
            self.dirty = True
            return True
        if now_wall is not None and ts > float(rec.get("last_changed", 0.0)):
            rec["last_changed"] = ts
            self.dirty = True
        return False

    def catalog_status(self) -> list[dict]:
        rows: list[dict] = []
        for item_id, meta in ITEM_CATALOG.items():
            rec = self.items[item_id]
            rows.append({
                "id": item_id,
                **meta,
                "owned": True,
                "out": bool(rec["out"]),
                "locked": bool(rec["locked"]),
                "uses": int(rec["uses"]),
                "last_changed": float(rec["last_changed"]),
            })
        return rows

    def _pick_diverse_toy(
        self,
        candidates: list[str],
        *,
        cognitive=None,
        self_identity=None,
        rng=None,
    ) -> str:
        r = rng or random
        recent_set = set(self._recent_taken)
        fresh = [c for c in candidates if c not in recent_set]
        pool = fresh if fresh else list(candidates)
        if self_identity is not None and hasattr(self_identity, "get_affinity"):
            weights = []
            for c in pool:
                aff = float(self_identity.get_affinity("toys", c))
                uses = int(self.items.get(c, {}).get("uses", 0))
                novelty_bonus = 1.35 if uses == 0 else (1.0 / (1.0 + min(uses, 10) * 0.08))
                w = max(0.12, (1.0 + aff * 0.75) * novelty_bonus)
                if cognitive is not None and hasattr(cognitive, "contextual_score"):
                    cs = float(cognitive.contextual_score("backpack_item", c))
                    w = max(0.06, w * (1.0 + max(-0.5, min(0.5, cs * 0.4))))
                weights.append(w)
            if hasattr(r, "choices"):
                return r.choices(pool, weights=weights, k=1)[0]
            return r.choice(pool)
        if cognitive is not None and hasattr(cognitive, "choose_contextual") and r.random() < 0.35:
            return cognitive.choose_contextual("backpack_item", pool)
        return r.choice(pool)

    def decide_action(
        self,
        now_mono: float,
        *,
        emotion: str = "observando",
        energy: float = 0.8,
        hunger: float = 0.2,
        treats_stock: int = 99,
        audio_groove: float = 0.0,
        external_music_playing: bool = False,
        asleep: bool = False,
        at_desk: bool = False,
        focus_active: bool = False,
        ball_idle_s: float = 0.0,
        notebook_idle_s: float = 0.0,
        music_box_idle_s: float = 0.0,
        laser_idle_s: float = 0.0,
        jetpack_idle_s: float = 0.0,
        jetpack_flying: bool = False,
        extra_idle_s: dict[str, float] | None = None,
        mischief_count: int = 0,
        notebook_task_pending: bool = False,
        jetpack_equipped: bool = False,
        autonomy_level: str = "full",
        cognitive=None,
        self_identity=None,
        allow_autonomy: bool = True,
        min_gap_s: float = AUTONOMY_MIN_GAP_S,
        rng=None,
    ) -> dict | None:
        if not allow_autonomy or autonomy_level == "manual":
            return None
        music_active = bool(external_music_playing) or float(audio_groove) >= 0.22
        if music_active and self.is_out("music_box") and not self.is_locked("music_box"):
            self.last_autonomous_at = now_mono
            return {"action": "stow", "item": "music_box", "reason": "external_music_active"}
        if (
            jetpack_equipped
            and not jetpack_flying
            and not self.is_locked("jetpack")
            and (at_desk or float(jetpack_idle_s) >= JETPACK_STOW_IDLE_S)
        ):
            self.last_autonomous_at = now_mono
            return {"action": "stow", "item": "jetpack", "reason": "jetpack_idle"}
        if self.is_out("laser") and not self.is_locked("laser") and laser_idle_s >= LASER_MAX_SESSION_S:
            self.last_autonomous_at = now_mono
            self._laser_cooldown_until = now_mono + LASER_COOLDOWN_S
            return {"action": "stow", "item": "laser", "reason": "laser_session_done"}
        if now_mono - self.last_autonomous_at < max(5.0, float(min_gap_s)):
            return None
        r = rng or random

        if hunger >= 0.65 and not asleep and not self.is_out("treat") and not self.is_locked("treat"):
            self.last_autonomous_at = now_mono
            return {"action": "take", "item": "treat", "reason": "hungry_self_care"}

        if notebook_task_pending or focus_active:
            if not self.is_out("notebook") and not self.is_locked("notebook"):
                self.last_autonomous_at = now_mono
                return {"action": "take", "item": "notebook", "reason": "petos_task"}
            return None

        if asleep or energy < 0.22:
            stow_order = ("laser",) + EXTRA_TOY_IDS + ("music_box", "ball", "notebook")
            for item_id in stow_order:
                if self.is_out(item_id) and not self.is_locked(item_id):
                    if item_id == "notebook" and at_desk:
                        continue
                    self.last_autonomous_at = now_mono
                    return {"action": "stow", "item": item_id, "reason": "sleep_tidy"}
            if jetpack_equipped and not self.is_locked("jetpack"):
                self.last_autonomous_at = now_mono
                return {"action": "stow", "item": "jetpack", "reason": "sleep_tidy"}
            return None

        if isinstance(extra_idle_s, dict):
            for tid in EXTRA_TOY_IDS:
                if self.is_out(tid) and not self.is_locked(tid) and float(extra_idle_s.get(tid, 0.0)) >= TOY_STOW_IDLE_S * 1.4:
                    self.last_autonomous_at = now_mono
                    return {"action": "stow", "item": tid, "reason": "idle_toy"}

        if self.is_out("music_box") and not self.is_locked("music_box") and music_box_idle_s >= TOY_STOW_IDLE_S * 1.5:
            self.last_autonomous_at = now_mono
            return {"action": "stow", "item": "music_box", "reason": "idle_toy"}

        if self.is_out("ball") and not self.is_locked("ball") and ball_idle_s >= BALL_STOW_IDLE_S:
            if emotion in ("observando", "contente", "triste", "entediado") or r.random() < 0.65:
                self.last_autonomous_at = now_mono
                return {"action": "stow", "item": "ball", "reason": "idle_ball"}

        if self.is_out("notebook") and not self.is_locked("notebook") and not at_desk and notebook_idle_s >= NOTEBOOK_STOW_IDLE_S:
            if r.random() < 0.6:
                self.last_autonomous_at = now_mono
                return {"action": "stow", "item": "notebook", "reason": "idle_notebook"}

        if mischief_count >= 2 and r.random() < 0.5:
            self.last_autonomous_at = now_mono
            return {"action": "tidy_notes", "item": "notes", "reason": "tidy_mess"}

        if audio_groove >= 0.35:
            if not self.is_out("disco_ball") and not self.is_locked("disco_ball") and r.random() < 0.55:
                self.last_autonomous_at = now_mono
                return {"action": "take", "item": "disco_ball", "reason": "party_groove"}

        active_toys_count = sum(1 for k in ALL_PLAYABLE_TOY_IDS if self.is_out(k))
        if (
            autonomy_level == "full"
            and emotion in _JETPACK_MOODS
            and energy >= 0.50
            and not jetpack_equipped
            and not self.is_locked("jetpack")
            and r.random() < 0.24
        ):
            self.last_autonomous_at = now_mono
            return {"action": "take", "item": "jetpack", "reason": "jetpack_adventure"}

        if emotion in _PLAY_ELIGIBLE_MOODS and energy >= 0.34 and active_toys_count < 3 and not at_desk:
            candidates: list[str] = []
            for tid in ALL_PLAYABLE_TOY_IDS:
                if tid == "laser":
                    continue
                if music_active and tid in MUSIC_CLASH_TOYS:
                    continue
                if not self.is_out(tid) and not self.is_locked(tid):
                    candidates.append(tid)
            if not self.is_out("laser") and not self.is_locked("laser") and now_mono >= self._laser_cooldown_until:
                candidates.append("laser")
            if candidates:
                if cognitive is not None and hasattr(cognitive, "contextual_score"):
                    filtered = [c for c in candidates if cognitive.contextual_score("backpack_item", c) > -0.45]
                    if filtered:
                        candidates = filtered
                if active_toys_count == 0 or emotion == "entediado":
                    chance = 0.78 if autonomy_level == "full" else 0.52
                else:
                    chance = 0.58 if autonomy_level == "full" else 0.36
                if r.random() < chance:
                    chosen = self._pick_diverse_toy(
                        candidates,
                        cognitive=cognitive,
                        self_identity=self_identity,
                        rng=r,
                    )
                    self.last_autonomous_at = now_mono
                    reason = "bored_play" if emotion == "entediado" else "playful_mood"
                    return {"action": "take", "item": chosen, "reason": reason}
        return None


def merge_inventory_dicts(a: dict, b: dict) -> dict:
    ia = PetInventory(raw=a if isinstance(a, dict) else {})
    ib = PetInventory(raw=b if isinstance(b, dict) else {})
    out = PetInventory(raw=ia.to_dict())
    out.total_auto_actions = max(ia.total_auto_actions, ib.total_auto_actions)
    for item_id in ITEM_CATALOG:
        ra = ia.items[item_id]
        rb = ib.items[item_id]
        newer = rb if rb["last_changed"] >= ra["last_changed"] else ra
        out.items[item_id] = {
            "owned": True,
            "out": bool(newer["out"]),
            "locked": bool(newer["locked"]),
            "uses": max(int(ra["uses"]), int(rb["uses"])),
            "last_changed": max(float(ra["last_changed"]), float(rb["last_changed"])),
        }
    return out.to_dict()
