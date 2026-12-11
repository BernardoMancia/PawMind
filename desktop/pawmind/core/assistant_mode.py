from __future__ import annotations

from datetime import date
from pathlib import Path
import random
import time

from ..store import read_json, write_json

_WORK_ACTIVITIES = frozenset({"PROGRAMMING", "WRITING", "WORK", "STUDY"})

_NUDGE_PHRASES: dict[str, dict[str, tuple[str, ...]]] = {
    "save": {
        "palacio": (
            "Ei{owner}, você está focado há um tempão! Dá aquele Ctrl+S maroto antes que a pizza esfrie!",
            "Modo assistente ligado{owner}: já salvou seu progresso hoje? Um Ctrl+S agora evita dor de cabeça!",
        ),
        "lupy": (
            "Ei{owner}, esse flow tá no ritmo certo! Salva seu projeto agora pra não perder nenhuma faixa!",
            "Check rápido do estúdio{owner}: aperta Ctrl+S e garante seu progresso!",
        ),
        "dokkie": (
            "Au-au{owner}! Que foco incrível! Lembra de apertar Ctrl+S para guardar tudo certinho!",
            "O Good Boy passou aqui só pra lembrar do Ctrl+S{owner}!",
        ),
        "delphy": (
            "Organização de ateliê{owner}: já salvou o arquivo? Melhor salvar agora do que perder a peça inteira!",
            "Checklist da chef maker{owner}: Ctrl+S em dia, foco em dia!",
        ),
        "luke": (
            "Oiê{owner}! Passando devagarinho pra lembrar de salvar seu trabalho (Ctrl+S)!",
            "Asinhas de plantão{owner}: um Ctrl+S agora deixa tudo seguro e tranquilo!",
        ),
    },
    "break": {
        "palacio": (
            "Opa{owner}, já faz um bom tempo na mesma tarefa! Que tal 5 minutinhos pra esticar as costas e pegar um café?",
            "Até o guaxinim mais teimoso faz pausa{owner}: levanta, respira fundo e volta renovado!",
        ),
        "lupy": (
            "Pausa de 5 minutos no estúdio{owner}! Dá um descanso pros ouvidos e pros olhos pra manter a criatividade alta!",
            "Intervalo estratégico{owner}: estica os ombros e solta uma música leve!",
        ),
        "dokkie": (
            "Au-au{owner}! Faz tempo que você tá trabalhando sem parar — bora esticar as patinhas por 5 minutos?",
            "Pausa merecida{owner}! Respira fundo, olha pra longe da tela e já volta com energia total!",
        ),
        "delphy": (
            "Pausa inteligente no ateliê{owner}: 5 minutinhos de café e alongamento aumentam a qualidade do seu trabalho!",
            "Hora da pausa do foco{owner}! Descansa os olhos um pouquinho que eu vigio a tela!",
        ),
        "luke": (
            "Eiê{owner}, você mandou super bem nesse bloco! Dá uma pausinha carinhosa pra descansar os olhos!",
            "Pausa abraçável{owner}: alonga os braços, respira fundo e toma um cafezinho!",
        ),
    },
    "hydrate": {
        "palacio": (
            "Lembrete amigo do seu assistente{owner}: bora tomar um copo d'água agora! (Prometo que não é remédio!)",
            "Hora de hidratar{owner}! Um copo d'água mantém a mente afiada pro próximo desafio!",
        ),
        "lupy": (
            "Hidratação em dia{owner}! Bebe uma água agora pra manter os neurônios vibrando no ritmo certo!",
            "Check de água do estúdio{owner}: um golinho agora faz diferença!",
        ),
        "dokkie": (
            "Au-au! Hora da água{owner}! Cuida bem de você que eu fico aqui torcendo!",
            "Lembrete do Good Boy{owner}: bebe um copo d'água fresquinha agora!",
        ),
        "delphy": (
            "Combustível oficial do ateliê{owner}: hora de beber um copo d'água!",
            "Pausa rápida de hidratação{owner}: corpo hidratado, criatividade no máximo!",
        ),
        "luke": (
            "Oiê{owner}! Lembrei que faz um tempinho desde o último copo d'água — bora beber um pouquinho?",
            "Cuidando de você{owner}: um copo d'água agora vai te fazer super bem!",
        ),
    },
}


class AssistantDirector:
    def __init__(self, path: Path | None = None, raw: dict | None = None):
        self.path = Path(path) if path is not None else None
        self.enabled: bool = True
        self.hydrate_interval_min: int = 75
        self.save_nudge_min: int = 45
        self.break_nudge_min: int = 90
        self.work_streak_s: float = 0.0
        self._idle_sec: float = 0.0
        self.nudges_today: int = 0
        self.nudges_date: str = date.today().isoformat()
        now = time.monotonic()
        self._last_tick_mono: float = now
        self._last_hydrate_mono: float = now
        self._last_save_mono: float = now
        self._last_break_mono: float = now
        if raw is not None:
            self._load_dict(raw)
        elif self.path is not None:
            self.load()

    def _load_dict(self, data: dict):
        if not isinstance(data, dict):
            return
        self.enabled = bool(data.get("enabled", True))
        self.hydrate_interval_min = max(15, min(240, int(data.get("hydrate_interval_min", 75) or 75)))
        self.save_nudge_min = max(10, min(180, int(data.get("save_nudge_min", 45) or 45)))
        self.break_nudge_min = max(20, min(240, int(data.get("break_nudge_min", 90) or 90)))
        today = date.today().isoformat()
        saved_date = str(data.get("nudges_date", "") or "")
        self.nudges_date = today
        self.nudges_today = max(0, int(data.get("nudges_today", 0) or 0)) if saved_date == today else 0

    def load(self):
        if self.path is None:
            return
        data = read_json(self.path, default=None)
        if isinstance(data, dict):
            self._load_dict(data)

    def save(self):
        if self.path is None:
            return
        write_json(self.path, self.to_dict())

    def to_dict(self) -> dict:
        return {
            "version": 1,
            "enabled": bool(self.enabled),
            "hydrate_interval_min": int(self.hydrate_interval_min),
            "save_nudge_min": int(self.save_nudge_min),
            "break_nudge_min": int(self.break_nudge_min),
            "nudges_today": int(self.nudges_today),
            "nudges_date": str(self.nudges_date),
        }

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)
        self.save()

    def configure(self, *, hydrate_interval_min: int | None = None, save_nudge_min: int | None = None, break_nudge_min: int | None = None):
        if hydrate_interval_min is not None:
            self.hydrate_interval_min = max(15, min(240, int(hydrate_interval_min)))
        if save_nudge_min is not None:
            self.save_nudge_min = max(10, min(180, int(save_nudge_min)))
        if break_nudge_min is not None:
            self.break_nudge_min = max(20, min(240, int(break_nudge_min)))
        self.save()

    def should_suppress_mischief(self) -> bool:
        return bool(self.enabled)

    def allows_friendly_memes_and_notes(self, *, focus_active: bool = False) -> bool:
        return not bool(focus_active)

    def _pick_phrase(self, kind: str, pet_id: str, owner_name: str) -> str:
        by_pet = _NUDGE_PHRASES.get(kind, _NUDGE_PHRASES["hydrate"])
        pool = by_pet.get(str(pet_id or "").lower(), by_pet["palacio"])
        tag = f", {owner_name}" if owner_name else ""
        return random.choice(pool).format(owner=tag)

    def tick(
        self,
        now_mono: float,
        *,
        activity: str = "IDLE",
        owner_name: str = "",
        pet_id: str = "palacio",
        asleep: bool = False,
        fullscreen: bool = False,
    ) -> dict | None:
        dt = max(0.0, min(300.0, float(now_mono) - self._last_tick_mono))
        self._last_tick_mono = float(now_mono)
        if not self.enabled or asleep or fullscreen:
            return None

        today = date.today().isoformat()
        if self.nudges_date != today:
            self.nudges_date = today
            self.nudges_today = 0

        act = str(activity or "IDLE").upper()
        if act in _WORK_ACTIVITIES:
            self._idle_sec = 0.0
            self.work_streak_s += dt
        elif act == "IDLE":
            self._idle_sec += dt
            decay_rate = 1.5 if self._idle_sec >= 120.0 else 0.25
            self.work_streak_s = max(0.0, self.work_streak_s - dt * decay_rate)
        else:
            self._idle_sec = 0.0
            self.work_streak_s = max(0.0, self.work_streak_s - dt * 0.25)

        if self.work_streak_s >= self.break_nudge_min * 60.0 and (now_mono - self._last_break_mono) >= self.break_nudge_min * 60.0:
            self._last_break_mono = now_mono
            self.work_streak_s = 0.0
            self.nudges_today += 1
            return {
                "kind": "break",
                "icon": "☕",
                "title": "Pausa do Assistente",
                "text": self._pick_phrase("break", pet_id, owner_name),
            }

        if self.work_streak_s >= self.save_nudge_min * 60.0 and (now_mono - self._last_save_mono) >= self.save_nudge_min * 60.0:
            self._last_save_mono = now_mono
            self.nudges_today += 1
            return {
                "kind": "save",
                "icon": "💾",
                "title": "Lembrete de Foco",
                "text": self._pick_phrase("save", pet_id, owner_name),
            }

        if (now_mono - self._last_hydrate_mono) >= self.hydrate_interval_min * 60.0:
            self._last_hydrate_mono = now_mono
            self.nudges_today += 1
            return {
                "kind": "hydrate",
                "icon": "💧",
                "title": "Hora de Hidratar",
                "text": self._pick_phrase("hydrate", pet_id, owner_name),
            }

        return None
