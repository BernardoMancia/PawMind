from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
import re
import time
import uuid

from ..store import read_json, write_json

VALID_RECURRENCES = ("once", "daily", "weekdays", "interval_min")
RECURRENCE_LABELS = {
    "once": "Uma vez",
    "daily": "Todo dia",
    "weekdays": "Dias úteis",
    "interval_min": "Repetir em intervalo",
}

_TRIGGER_RX = re.compile(
    r"\b(?:me\s+lembr[ae]|lembr[ae](?:-me)?|criar\s+lembrete|novo\s+lembrete|lembrete|avise(?:-me)?|me\s+avis[ae]|agend[ae])\b",
    re.I,
)
_EVERY_RX = re.compile(
    r"\ba\s+cada\s+(\d{1,3})\s*(minutos?|mins?|m|horas?|hrs?|h)\b",
    re.I,
)
_IN_RX = re.compile(
    r"\b(?:daqui\s+a|em|dentro\s+de)\s+(\d{1,3})\s*(minutos?|mins?|m|horas?|hrs?|h)\b",
    re.I,
)
_AT_RX = re.compile(
    r"(?:\b(?:[àa]s?|para\s+[àa]s?)\s+)?(\d{1,2})\s*(?:h|:)\s*(\d{2})?(?!\w)",
    re.I,
)
_DAILY_RX = re.compile(r"\b(?:todo\s+dia|todos\s+os\s+dias|diari[ao](?:mente)?)\b", re.I)
_WEEKDAYS_RX = re.compile(r"\b(?:dias\s+[úu]teis|segunda\s+a\s+sexta)\b", re.I)
_TOMORROW_RX = re.compile(r"\bamanh[ãa]\b", re.I)


@dataclass
class Reminder:
    id: str
    title: str
    due_ts: float
    recurrence: str = "once"
    interval_min: int = 0
    enabled: bool = True
    completed: bool = False
    snooze_count: int = 0
    created_ts: float = 0.0
    last_fired_ts: float = 0.0
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict) -> "Reminder | None":
        if not isinstance(raw, dict):
            return None
        title = str(raw.get("title") or "").strip()[:160]
        if not title:
            return None
        rec = str(raw.get("recurrence") or "once").strip().lower()
        if rec not in VALID_RECURRENCES:
            rec = "once"
        try:
            due_ts = float(raw.get("due_ts", 0.0))
        except (TypeError, ValueError):
            return None
        if due_ts <= 0.0:
            return None
        return cls(
            id=str(raw.get("id") or uuid.uuid4().hex[:10])[:32],
            title=title,
            due_ts=due_ts,
            recurrence=rec,
            interval_min=max(0, min(10080, int(raw.get("interval_min", 0) or 0))),
            enabled=bool(raw.get("enabled", True)),
            completed=bool(raw.get("completed", False)),
            snooze_count=max(0, int(raw.get("snooze_count", 0) or 0)),
            created_ts=float(raw.get("created_ts", due_ts) or due_ts),
            last_fired_ts=float(raw.get("last_fired_ts", 0.0) or 0.0),
            notes=str(raw.get("notes") or "").strip()[:240],
        )


def _next_occurrence(due_ts: float, recurrence: str, interval_min: int, now_ts: float) -> float:
    base = max(due_ts, now_ts)
    if recurrence == "interval_min":
        step = max(1, int(interval_min or 30)) * 60.0
        nxt = due_ts + step
        while nxt <= now_ts:
            nxt += step
        return nxt
    dt = datetime.fromtimestamp(due_ts)
    now_dt = datetime.fromtimestamp(base)
    cand = dt
    if recurrence == "daily":
        while cand <= now_dt:
            cand += timedelta(days=1)
        return cand.timestamp()
    if recurrence == "weekdays":
        while cand <= now_dt or cand.weekday() >= 5:
            cand += timedelta(days=1)
        return cand.timestamp()
    return due_ts


def format_due_ptbr(due_ts: float, now_ts: float | None = None) -> str:
    now = datetime.fromtimestamp(time.time() if now_ts is None else now_ts)
    dt = datetime.fromtimestamp(due_ts)
    hm = dt.strftime("%H:%M")
    if dt.date() == now.date():
        return f"Hoje às {hm}"
    if dt.date() == (now + timedelta(days=1)).date():
        return f"Amanhã às {hm}"
    return dt.strftime("%d/%m às %H:%M")


def parse_reminder_command(text: str, now_ts: float | None = None) -> dict | None:
    raw = str(text or "").strip()
    if len(raw) < 5 or not _TRIGGER_RX.search(raw):
        return None
    now_val = time.time() if now_ts is None else float(now_ts)
    now_dt = datetime.fromtimestamp(now_val)
    recurrence = "once"
    interval_min = 0
    due_ts: float | None = None
    cleaned = _TRIGGER_RX.sub(" ", raw, count=1)

    m_every = _EVERY_RX.search(cleaned)
    if m_every:
        qty = max(1, int(m_every.group(1)))
        unit = m_every.group(2).lower()
        interval_min = qty * 60 if unit.startswith("h") else qty
        recurrence = "interval_min"
        due_ts = now_val + interval_min * 60.0
        cleaned = cleaned[: m_every.start()] + " " + cleaned[m_every.end() :]

    if due_ts is None:
        m_in = _IN_RX.search(cleaned)
        if m_in:
            qty = max(1, int(m_in.group(1)))
            unit = m_in.group(2).lower()
            mins = qty * 60 if unit.startswith("h") else qty
            due_ts = now_val + mins * 60.0
            cleaned = cleaned[: m_in.start()] + " " + cleaned[m_in.end() :]

    if _DAILY_RX.search(cleaned):
        recurrence = "daily"
        cleaned = _DAILY_RX.sub(" ", cleaned)
    elif _WEEKDAYS_RX.search(cleaned):
        recurrence = "weekdays"
        cleaned = _WEEKDAYS_RX.sub(" ", cleaned)

    is_tomorrow = bool(_TOMORROW_RX.search(cleaned))
    if is_tomorrow:
        cleaned = _TOMORROW_RX.sub(" ", cleaned)

    if due_ts is None:
        m_at = _AT_RX.search(cleaned)
        if m_at:
            hh = int(m_at.group(1))
            mm = int(m_at.group(2) or 0)
            if 0 <= hh <= 23 and 0 <= mm <= 59:
                target = now_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
                if is_tomorrow:
                    target += timedelta(days=1)
                elif target <= now_dt:
                    target += timedelta(days=1)
                if recurrence == "weekdays":
                    while target.weekday() >= 5:
                        target += timedelta(days=1)
                due_ts = target.timestamp()
                cleaned = cleaned[: m_at.start()] + " " + cleaned[m_at.end() :]

    if due_ts is None:
        return None

    title = re.sub(r"\s+", " ", cleaned).strip(" .,:;-?!\"'")
    title = re.sub(r"^(?:de|para|que|sobre|a|o)\s+", "", title, flags=re.I).strip(" .,:;-?!\"'")
    if not title:
        title = "Compromisso agendado"
    title = title[0].upper() + title[1:]
    summary = f"{title} ({format_due_ptbr(due_ts, now_val)})"
    return {
        "title": title[:160],
        "due_ts": float(due_ts),
        "recurrence": recurrence,
        "interval_min": int(interval_min),
        "summary": summary,
    }


class ReminderManager:
    def __init__(self, path: Path | None = None, raw: dict | None = None):
        self.path = Path(path) if path is not None else None
        self.items: list[Reminder] = []
        if raw is not None:
            self._load_dict(raw)
        elif self.path is not None:
            self.load()

    def _load_dict(self, data: dict):
        self.items = []
        if not isinstance(data, dict):
            return
        rows = data.get("items")
        if isinstance(rows, list):
            for row in rows[:200]:
                rem = Reminder.from_dict(row)
                if rem is not None:
                    self.items.append(rem)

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
            "items": [r.to_dict() for r in self.items[:200]],
        }

    def add(
        self,
        title: str,
        due_ts: float,
        *,
        recurrence: str = "once",
        interval_min: int = 0,
        notes: str = "",
        now_ts: float | None = None,
    ) -> Reminder:
        clean = str(title or "").strip()[:160]
        if not clean:
            raise ValueError("Informe o título do lembrete.")
        rec = recurrence if recurrence in VALID_RECURRENCES else "once"
        now_val = time.time() if now_ts is None else float(now_ts)
        rem = Reminder(
            id=uuid.uuid4().hex[:10],
            title=clean,
            due_ts=float(due_ts),
            recurrence=rec,
            interval_min=max(0, min(10080, int(interval_min or 0))),
            enabled=True,
            completed=False,
            snooze_count=0,
            created_ts=now_val,
            last_fired_ts=0.0,
            notes=str(notes or "").strip()[:240],
        )
        self.items.append(rem)
        self.save()
        return rem

    def get(self, reminder_id: str) -> Reminder | None:
        for rem in self.items:
            if rem.id == reminder_id:
                return rem
        return None

    def remove(self, reminder_id: str) -> bool:
        before = len(self.items)
        self.items = [r for r in self.items if r.id != reminder_id]
        if len(self.items) != before:
            self.save()
            return True
        return False

    def toggle(self, reminder_id: str, enabled: bool | None = None) -> Reminder | None:
        rem = self.get(reminder_id)
        if rem is None:
            return None
        rem.enabled = (not rem.enabled) if enabled is None else bool(enabled)
        self.save()
        return rem

    def complete(self, reminder_id: str, now_ts: float | None = None) -> Reminder | None:
        rem = self.get(reminder_id)
        if rem is None:
            return None
        now_val = time.time() if now_ts is None else float(now_ts)
        if rem.recurrence == "once":
            rem.completed = True
            rem.enabled = False
        else:
            rem.due_ts = _next_occurrence(rem.due_ts, rem.recurrence, rem.interval_min, now_val)
            rem.snooze_count = 0
            rem.last_fired_ts = 0.0
            rem.completed = False
        self.save()
        return rem

    def snooze(self, reminder_id: str, minutes: int = 10, now_ts: float | None = None) -> Reminder | None:
        rem = self.get(reminder_id)
        if rem is None:
            return None
        now_val = time.time() if now_ts is None else float(now_ts)
        mins = max(1, min(1440, int(minutes)))
        rem.due_ts = now_val + mins * 60.0
        rem.snooze_count += 1
        rem.last_fired_ts = 0.0
        rem.completed = False
        rem.enabled = True
        self.save()
        return rem

    def pop_due(self, now_ts: float | None = None) -> list[Reminder]:
        now_val = time.time() if now_ts is None else float(now_ts)
        due: list[Reminder] = []
        changed = False
        for rem in self.items:
            if not rem.enabled or rem.completed:
                continue
            if rem.due_ts <= now_val and (now_val - rem.last_fired_ts) >= 55.0:
                rem.last_fired_ts = now_val
                due.append(rem)
                changed = True
        if changed:
            self.save()
        return due

    def upcoming(self, limit: int = 60) -> list[Reminder]:
        ordered = sorted(self.items, key=lambda r: (r.completed, not r.enabled, r.due_ts))
        return ordered[: max(1, int(limit))]

    def active_count(self) -> int:
        return sum(1 for r in self.items if r.enabled and not r.completed)
