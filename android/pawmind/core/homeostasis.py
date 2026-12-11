import math
import time

from ..mathutil import clamp, valor_real
from ..store import read_json, write_json

SLEEP_BELOW = 0.18
WAKE_ABOVE = 0.6
BORED_BELOW = 0.35
LONELY_ABOVE = 0.5
TIRED_BELOW = 0.5
TEDIO_PRESO = 3.0
CARENCIA_PRESO = 2.0
ENGAGED_LEVEL = 0.6
ENGAGED_RISE_S = 20.0

STIMULUS = {
    "app": 0.08,
    "novelty": 0.2,
    "poke": 0.15,
    "drag": 0.2,
    "throw": 0.35,
    "mischief": 0.25,
    "caress": 0.08,
    "care": 0.14,
    "snack": 0.18,
    "chat": 0.22,
    "play": 0.25,
    "dance": 0.20,
    "poll": 0.22,
}
CONTACT = {
    "poke": 0.15,
    "drag": 0.1,
    "throw": 0.1,
    "caress": 0.30,
    "dismiss": 0.05,
    "care": 0.22,
    "snack": 0.22,
    "chat": 0.22,
    "play": 0.18,
    "joke": 0.15,
    "dance": 0.15,
    "poll": 0.22,
    "petos": 0.10,
}


class Drives:
    def __init__(self):
        self.energy = 1.0
        self.stimulation = 0.6
        self.contact = 0.0


    def stimulate(self, kind, scale=1.0):
        self.stimulation = clamp(self.stimulation + STIMULUS.get(kind, 0.0) * scale)

    def touched(self, kind, scale=1.0):
        self.contact = clamp(self.contact - CONTACT.get(kind, 0.0) * scale)


    def update(self, dt, prof, asleep, moving, arousal, user_away, engaged=False, preso=False, visitado=False):
        try:
            dt_f = float(dt)
        except (TypeError, ValueError):
            return
        if not math.isfinite(dt_f) or dt_f <= 0.0:
            return
        try:
            ar_f = float(arousal)
            if not math.isfinite(ar_f):
                ar_f = 0.0
        except (TypeError, ValueError):
            ar_f = 0.0
        sleep_rec = max(1e-3, float(prof.get("sleep_recover", 120.0) or 120.0))
        energy_span = max(1e-3, float(prof.get("energy_span", 600.0) or 600.0))
        stim_decay = max(1e-3, float(prof.get("stim_decay", 300.0) or 300.0))
        contact_span = max(1e-3, float(prof.get("contact_span", 300.0) or 300.0))
        if asleep:
            self.energy = clamp(self.energy + dt_f / sleep_rec)
        else:
            effort = 1.0 + 1.5 * float(bool(moving)) + max(0.0, ar_f)
            self.energy = clamp(self.energy - dt_f * effort / energy_span)
        if engaged and not asleep:
            self.stimulation = clamp(
                self.stimulation + (ENGAGED_LEVEL - self.stimulation) * min(1.0, dt_f / ENGAGED_RISE_S)
            )
        else:
            tedio = TEDIO_PRESO if preso else 1.0
            self.stimulation = clamp(self.stimulation - dt_f * tedio / stim_decay)
        if asleep:
            falta = 0.0
        else:
            falta = 0.3 if user_away else (CARENCIA_PRESO if preso and not visitado else 1.0)
        self.contact = clamp(self.contact + dt_f / contact_span * falta)

    def channels(self):
        return {
            "BOREDOM": clamp((BORED_BELOW - self.stimulation) / BORED_BELOW),
            "LONELY": clamp((self.contact - LONELY_ABOVE) / (1.0 - LONELY_ABOVE)),
            "FATIGUE": clamp((TIRED_BELOW - self.energy) / TIRED_BELOW),
        }

    def sleepy(self):
        return self.energy < SLEEP_BELOW

    def rested(self):
        return self.energy >= WAKE_ABOVE

    def describe(self):
        return f"energia {self.energy:.2f}  estimulação {self.stimulation:.2f}  contato {self.contact:.2f}"


    def save(self, path):
        data = {"energy": self.energy, "stimulation": self.stimulation,
                "contact": self.contact, "saved_at": time.time()}
        write_json(path, data)

    def load(self, path, prof):
        data = read_json(path, default=None)
        if not isinstance(data, dict):
            return False
        try:
            elapsed = max(0.0, time.time() - valor_real(data.get("saved_at", time.time()), 0.0, 1e13))
            energy = valor_real(data.get("energy", 1.0), 0.0, 1.0)
            stimulation = valor_real(data.get("stimulation", 0.6), 0.0, 1.0)
            contact = valor_real(data.get("contact", 0.0), 0.0, 1.0)
        except (TypeError, ValueError):
            return False
        p = prof if isinstance(prof, dict) else {}
        sleep_rec = max(1e-3, float(p.get("sleep_recover", 280.0)))
        stim_dec = max(1e-3, float(p.get("stim_decay", 600.0)))
        contact_sp = max(1e-3, float(p.get("contact_span", 1800.0)))
        self.energy = clamp(energy + elapsed / sleep_rec)
        self.stimulation = clamp(stimulation - elapsed / stim_dec)
        offline_cap = max(contact, 0.45)
        self.contact = min(offline_cap, clamp(contact + 0.15 * elapsed / contact_sp))
        return True
