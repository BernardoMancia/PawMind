from __future__ import annotations

import ast
import collections
import datetime
import json
import math
from pathlib import Path
import random
import re
import statistics
import sys
import threading
import time
import types

from ..store import _sem_nan, read_json, write_json

ALLOWED_IMPORTS = frozenset({
    "math",
    "random",
    "statistics",
    "collections",
    "datetime",
    "re",
    "json",
})

BLOCKED_CALLS = frozenset({
    "open",
    "eval",
    "exec",
    "compile",
    "__import__",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "input",
    "breakpoint",
    "type",
    "object",
    "memoryview",
    "dir",
    "help",
    "exit",
    "quit",
    "format",
    "format_map",
})

BLOCKED_ATTRS = frozenset({
    "gi_frame",
    "gi_code",
    "gi_yieldfrom",
    "cr_frame",
    "cr_code",
    "cr_await",
    "ag_frame",
    "ag_code",
    "f_back",
    "f_builtins",
    "f_globals",
    "f_locals",
    "f_code",
    "tb_frame",
    "tb_next",
    "format",
    "format_map",
    "mro",
    "subclasses",
})

ALLOWED_DUNDERS = frozenset({"__init__", "__repr__", "__str__", "__len__"})

_MAX_RANGE_LEN = 20_000
_MAX_POW_EXP = 64
_MAX_STR_LEN = 240
_MAX_FMT_WIDTH = 64
_MAX_TRACE_STEPS = 40_000
_MAX_TRACE_DEPTH = 32
_SAFE_FILE_RE = re.compile(r"^[a-z0-9_]{1,40}\.py$")
_FMT_WIDTH_RE = re.compile(r"\d+")
_BLOCKED_NODE_NAMES = (
    "AsyncFunctionDef",
    "AsyncFor",
    "AsyncWith",
    "Await",
    "Global",
    "Nonlocal",
    "Yield",
    "YieldFrom",
    "GeneratorExp",
    "Match",
    "match_case",
    "MatchClass",
    "MatchAs",
    "MatchStar",
    "MatchMapping",
    "MatchSequence",
    "MatchSingleton",
    "MatchValue",
    "MatchOr",
    "TryStar",
)
_BLOCKED_NODE_TYPES = tuple(
    t for n in _BLOCKED_NODE_NAMES if (t := getattr(ast, n, None)) is not None
)


class _SandboxLimitError(RuntimeError):
    pass


def _run_with_guard(fn, *, max_steps: int = _MAX_TRACE_STEPS, max_depth: int = _MAX_TRACE_DEPTH, budget_ms: float = 120.0):
    deadline = time.perf_counter() + max(0.01, float(budget_ms) / 1000.0)
    state = {"steps": 0, "depth": 0}

    def _trace(frame, event, arg):
        if frame.f_code.co_filename != "<self_module>":
            return None
        if event == "call":
            state["depth"] += 1
            if state["depth"] > max_depth:
                raise _SandboxLimitError("Profundidade máxima de chamadas excedida na sandbox.")
            return _trace
        if event == "return":
            state["depth"] = max(0, state["depth"] - 1)
            return _trace
        if event == "line":
            state["steps"] += 1
            if state["steps"] > max_steps:
                raise _SandboxLimitError("Limite máximo de instruções excedido na sandbox.")
            if (state["steps"] & 255) == 0 and time.perf_counter() > deadline:
                raise _SandboxLimitError("Tempo máximo de execução excedido na sandbox.")
        return _trace

    prev = sys.gettrace()
    sys.settrace(_trace)
    try:
        return fn()
    finally:
        sys.settrace(prev)


def _safe_range(*args):
    r = range(*args)
    if len(r) > _MAX_RANGE_LEN:
        raise ValueError(f"range() excedeu o limite seguro ({_MAX_RANGE_LEN}).")
    return r


def _safe_pow(base, exp, mod=None):
    if mod is None:
        if isinstance(exp, (int, float)) and (not math.isfinite(exp) or abs(exp) > _MAX_POW_EXP):
            raise ValueError(f"Expoente excedeu o limite seguro ({_MAX_POW_EXP}).")
        return pow(base, exp)
    return pow(base, exp, mod)


def _safe_re_guard(pattern: str, text: str):
    p = str(pattern)
    t = str(text)
    if len(p) > 128 or len(t) > 2000:
        raise ValueError("Expressão regular ou texto excedeu o limite seguro.")
    return p, t


def _safe_re_search(pattern, text, flags=0):
    p, t = _safe_re_guard(pattern, text)
    return re.search(p, t, flags)


def _safe_re_match(pattern, text, flags=0):
    p, t = _safe_re_guard(pattern, text)
    return re.match(p, t, flags)


def _safe_re_findall(pattern, text, flags=0):
    p, t = _safe_re_guard(pattern, text)
    return re.findall(p, t, flags)[:200]


def _safe_re_sub(pattern, repl, text, count=0, flags=0):
    p, t = _safe_re_guard(pattern, text)
    return re.sub(p, str(repl)[:200], t, count=count, flags=flags)[:2000]


def _safe_re_split(pattern, text, maxsplit=0, flags=0):
    p, t = _safe_re_guard(pattern, text)
    return re.split(p, t, maxsplit=maxsplit, flags=flags)[:200]


def _safe_json_loads(raw):
    s = str(raw)
    if len(s) > 16384:
        raise ValueError("JSON excedeu o limite seguro (16 KB).")
    return json.loads(s, parse_constant=_sem_nan)


def _safe_json_dumps(obj, **kw):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)[:16384]


_SAFE_RNG = random.Random()


def _safe_deque(iterable=(), maxlen=None):
    lim = 256 if maxlen is None else max(0, min(256, int(maxlen)))
    return collections.deque(iterable, maxlen=lim)


SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "map": map,
    "max": max,
    "min": min,
    "pow": _safe_pow,
    "range": _safe_range,
    "reversed": reversed,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
    "True": True,
    "False": False,
    "None": None,
}

_SAFE_MODULES = {
    "math": types.SimpleNamespace(
        sqrt=math.sqrt,
        sin=math.sin,
        cos=math.cos,
        tan=math.tan,
        asin=math.asin,
        acos=math.acos,
        atan=math.atan,
        atan2=math.atan2,
        floor=math.floor,
        ceil=math.ceil,
        fabs=math.fabs,
        exp=math.exp,
        log=math.log,
        log2=math.log2,
        log10=math.log10,
        isnan=math.isnan,
        isinf=math.isinf,
        isfinite=math.isfinite,
        hypot=math.hypot,
        pi=math.pi,
        e=math.e,
        tau=math.tau,
    ),
    "random": types.SimpleNamespace(
        random=_SAFE_RNG.random,
        uniform=_SAFE_RNG.uniform,
        randint=_SAFE_RNG.randint,
        randrange=_SAFE_RNG.randrange,
        choice=_SAFE_RNG.choice,
        choices=_SAFE_RNG.choices,
        sample=_SAFE_RNG.sample,
        shuffle=_SAFE_RNG.shuffle,
        gauss=_SAFE_RNG.gauss,
    ),
    "statistics": types.SimpleNamespace(
        mean=statistics.mean,
        median=statistics.median,
        mode=statistics.mode,
        stdev=statistics.stdev,
        pstdev=statistics.pstdev,
        variance=statistics.variance,
        pvariance=statistics.pvariance,
    ),
    "collections": types.SimpleNamespace(
        Counter=collections.Counter,
        deque=_safe_deque,
        defaultdict=collections.defaultdict,
    ),
    "datetime": types.SimpleNamespace(
        datetime=datetime.datetime,
        date=datetime.date,
        time=datetime.time,
        timedelta=datetime.timedelta,
        timezone=datetime.timezone,
    ),
    "re": types.SimpleNamespace(
        search=_safe_re_search,
        match=_safe_re_match,
        findall=_safe_re_findall,
        sub=_safe_re_sub,
        split=_safe_re_split,
        escape=re.escape,
        IGNORECASE=re.IGNORECASE,
        I=re.I,
    ),
    "json": types.SimpleNamespace(
        loads=_safe_json_loads,
        dumps=_safe_json_dumps,
    ),
}


def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = str(name or "").split(".")[0]
    if level != 0 or root not in ALLOWED_IMPORTS:
        raise ImportError(f"Importação bloqueada pela Sandbox AST: {name!r}")
    src = _SAFE_MODULES[root]
    return types.SimpleNamespace(**vars(src))


def _safe_build_class(func, name, *bases, **kwds):
    if bases or kwds:
        raise TypeError("Herança e metaclasses não são permitidas na Sandbox AST.")
    return __build_class__(func, name)


class SafeModuleValidator:
    MAX_CODE_BYTES = 12288
    MAX_AST_NODES = 750

    @classmethod
    def validate(cls, code: str) -> tuple[bool, list[str]]:
        errors: list[str] = []
        src = str(code or "")
        if not src.strip():
            return False, ["Código vazio."]
        if len(src.encode("utf-8")) > cls.MAX_CODE_BYTES:
            return False, [f"Código excede o limite de {cls.MAX_CODE_BYTES} bytes."]
        try:
            tree = ast.parse(src, mode="exec")
        except SyntaxError as exc:
            return False, [f"Erro de sintaxe: {exc.msg} (linha {exc.lineno})"]

        nodes = list(ast.walk(tree))
        if len(nodes) > cls.MAX_AST_NODES:
            errors.append(f"AST muito grande ({len(nodes)} > {cls.MAX_AST_NODES}).")

        has_class = False
        has_entry = False
        for node in nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root not in ALLOWED_IMPORTS:
                        errors.append(f"Import proibido: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level and node.level > 0:
                    errors.append("Import relativo proibido.")
                mod = (node.module or "").split(".")[0]
                if mod not in ALLOWED_IMPORTS:
                    errors.append(f"Import proibido: from {node.module}")
                if any(a.name == "*" for a in node.names):
                    errors.append("Import curinga (*) proibido.")
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
                    errors.append(f"Chamada proibida: {node.func.id}()")
                elif isinstance(node.func, ast.Attribute) and node.func.attr in BLOCKED_CALLS:
                    errors.append(f"Método proibido: .{node.func.attr}()")
            elif isinstance(node, ast.Attribute):
                attr = node.attr
                if attr in BLOCKED_ATTRS or (attr.startswith("_") and attr not in ALLOWED_DUNDERS):
                    errors.append(f"Acesso de atributo proibido na sandbox: .{attr}")
            elif isinstance(node, ast.Name):
                if (node.id.startswith("__") and node.id.endswith("__")) and node.id not in ALLOWED_DUNDERS:
                    errors.append(f"Identificador interno proibido: {node.id}")
            elif isinstance(node, ast.FunctionDef):
                if node.name.startswith("__") and node.name.endswith("__") and node.name not in ALLOWED_DUNDERS:
                    errors.append(f"Método especial proibido na sandbox: {node.name}")
            elif isinstance(node, ast.While):
                errors.append("Loop 'while' proibido na sandbox; use 'for' limitado.")
            elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.LShift, ast.RShift)):
                errors.append("Deslocamento de bits proibido na sandbox.")
            elif isinstance(node, ast.AugAssign) and isinstance(node.op, (ast.Mult, ast.Pow, ast.LShift, ast.RShift)):
                errors.append("Atribuição composta potencialmente explosiva proibida na sandbox.")
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                if isinstance(node.left, ast.BinOp) and isinstance(node.left.op, ast.Pow):
                    errors.append("Potenciação encadeada proibida na sandbox.")
                if not isinstance(node.right, ast.Constant) or not isinstance(node.right.value, (int, float)):
                    errors.append("Expoente variável proibido na sandbox; use pow() com limite seguro.")
                elif not math.isfinite(node.right.value) or abs(node.right.value) > _MAX_POW_EXP:
                    errors.append(f"Expoente literal excede limite seguro ({_MAX_POW_EXP}).")
            elif isinstance(node, ast.FormattedValue) and node.format_spec is not None:
                if isinstance(node.format_spec, ast.JoinedStr):
                    for part in node.format_spec.values:
                        if isinstance(part, ast.FormattedValue):
                            errors.append("Especificador de formato dinâmico proibido na sandbox.")
                        elif isinstance(part, ast.Constant) and isinstance(part.value, str):
                            if any(int(m.group(0)) > _MAX_FMT_WIDTH for m in _FMT_WIDTH_RE.finditer(part.value)):
                                errors.append(f"Largura de formatação excede limite seguro ({_MAX_FMT_WIDTH}).")
                else:
                    errors.append("Especificador de formato não suportado na sandbox.")
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
                for side in (node.left, node.right):
                    if isinstance(side, ast.Constant) and isinstance(side.value, int) and abs(side.value) > _MAX_RANGE_LEN:
                        errors.append(f"Multiplicação de sequência excede limite seguro ({_MAX_RANGE_LEN}).")
            elif isinstance(node, _BLOCKED_NODE_TYPES):
                errors.append(f"Construção não permitida na sandbox: {type(node).__name__}")
            elif isinstance(node, ast.ClassDef) and node.name == "LearnedModule":
                has_class = True
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name in ("on_tick", "learn"):
                        has_entry = True

        def _check_loop_depth(curr, depth: int = 0):
            nxt = depth + (1 if isinstance(curr, ast.For) else 0)
            if nxt > 2:
                errors.append("Profundidade máxima de loops 'for' excedida (máx. 2).")
                return
            if depth > 0 and isinstance(curr, ast.AugAssign) and isinstance(curr.op, ast.Add):
                if isinstance(curr.target, ast.Name) and isinstance(curr.value, ast.Name) and curr.target.id == curr.value.id:
                    errors.append("Duplicação acumulativa (x += x) dentro de loop proibida na sandbox.")
            if depth > 0 and isinstance(curr, ast.Assign):
                val = curr.value
                if isinstance(val, ast.BinOp) and isinstance(val.op, ast.Mult) and isinstance(val.left, ast.Name) and isinstance(val.right, ast.Name):
                    if any(isinstance(t, ast.Name) and t.id in (val.left.id, val.right.id) for t in curr.targets):
                        errors.append("Auto-multiplicação dentro de loop proibida na sandbox.")
            for child in ast.iter_child_nodes(curr):
                _check_loop_depth(child, nxt)

        _check_loop_depth(tree, 0)

        if not has_class:
            errors.append("O módulo deve definir 'class LearnedModule'.")
        elif not has_entry:
            errors.append("'LearnedModule' deve definir método 'on_tick(self, api)' ou 'learn(self, api)'.")

        return (len(errors) == 0), errors


class PetSandboxAPI:
    def __init__(
        self,
        *,
        state_store: dict | None = None,
        emotion: str = "observando",
        neuromodulators: dict | None = None,
        owner_name: str = "",
        activity: str = "IDLE",
        energy: float = 0.8,
        favorites: list | None = None,
        dislikes: list | None = None,
        hour: int | None = None,
        search_fn=None,
        remember_fn=None,
        reinforce_pref_fn=None,
    ):
        self._state = state_store if isinstance(state_store, dict) else {}
        self.emotion = str(emotion or "observando")
        self.neuromodulators = dict(neuromodulators or {})
        self.owner_name = str(owner_name or "")
        self.activity = str(activity or "IDLE")
        self.energy = float(energy)
        self.favorites = list(favorites or [])
        self.dislikes = list(dislikes or [])
        self.hour = datetime.datetime.now().hour if hour is None else int(hour)
        self._search_fn = search_fn
        self._remember_fn = remember_fn
        self._reinforce_pref_fn = reinforce_pref_fn
        self.proposals: list[dict] = []
        self.notes: list[str] = []

    def get_state(self, key: str, default=None):
        return self._state.get(str(key)[:48], default)

    def set_state(self, key: str, value):
        k = str(key)[:48]
        if len(self._state) >= 64 and k not in self._state:
            return
        if isinstance(value, bool) or value is None:
            self._state[k] = value
        elif isinstance(value, int):
            self._state[k] = max(-10**12, min(10**12, value))
        elif isinstance(value, float):
            if math.isfinite(value):
                self._state[k] = value
        elif isinstance(value, str):
            self._state[k] = value[:_MAX_STR_LEN]
        elif isinstance(value, list):
            cleaned = []
            for x in value[:20]:
                if isinstance(x, bool):
                    cleaned.append(x)
                elif isinstance(x, int):
                    cleaned.append(max(-10**12, min(10**12, x)))
                elif isinstance(x, float):
                    if math.isfinite(x):
                        cleaned.append(x)
                elif isinstance(x, str):
                    cleaned.append(x[:_MAX_STR_LEN])
            self._state[k] = cleaned

    def search_memories(self, query: str, top_k: int = 3) -> list[str]:
        if callable(self._search_fn):
            try:
                rows = self._search_fn(str(query)[:120], top_k=max(1, min(5, int(top_k))))
                return [str(r.get("text", ""))[:140] for r in rows if isinstance(r, dict)]
            except Exception:
                return []
        return []

    def remember(self, text: str, tags: str = "self_module"):
        clean = str(text or "").strip()[:240]
        if not clean:
            return
        self.notes.append(clean)
        if callable(self._remember_fn):
            try:
                self._remember_fn(clean, tags=str(tags)[:60])
            except Exception:
                pass

    def reinforce_preference(self, domain: str, item: str, valence: float):
        if callable(self._reinforce_pref_fn):
            try:
                self._reinforce_pref_fn(str(domain)[:24], str(item)[:32], max(-1.0, min(1.0, float(valence))))
            except Exception:
                pass

    def propose_speech(self, text: str, emotion: str = "", delivery: str = "normal"):
        if len(self.proposals) >= 3:
            return
        clean = str(text or "").strip()[:220]
        if clean:
            self.proposals.append({
                "action": "speak_free",
                "text": clean,
                "emotion": str(emotion or self.emotion),
                "delivery": str(delivery or "normal"),
            })

    def propose_meme(self, title: str, top: str, bottom: str, template: str = "classic_meme", sticker: str = "sparkle"):
        if len(self.proposals) >= 3:
            return
        self.proposals.append({
            "action": "send_meme",
            "title": str(title)[:60],
            "top": str(top)[:120],
            "bottom": str(bottom)[:140],
            "template": str(template)[:28],
            "sticker": str(sticker)[:24],
        })

    def propose_music(self, style: str = "lofi"):
        if len(self.proposals) >= 3:
            return
        self.proposals.append({"action": "play_or_compose", "style": str(style)[:24]})

    def propose_toy(self, toy_id: str):
        if len(self.proposals) >= 3:
            return
        self.proposals.append({"action": "use_toy", "toy": str(toy_id)[:24]})


_OFFLINE_MODULE_BLUEPRINTS: list[dict] = [
    {
        "slug": "adaptive_mood_dj",
        "title": "DJ Emocional Adaptativo",
        "description": "Observa padrões de horário, energia e anandamida para sugerir músicas combinando com a vibe.",
        "code": (
            "class LearnedModule:\n"
            "    def on_tick(self, api):\n"
            "        ticks = int(api.get_state('ticks', 0)) + 1\n"
            "        api.set_state('ticks', ticks)\n"
            "        anan = float(api.neuromodulators.get('ANANDAMIDE', 0.0))\n"
            "        if ticks % 3 == 0 and anan >= 4.0:\n"
            "            style = 'synthwave' if api.hour >= 20 or api.hour < 5 else 'lofi'\n"
            "            api.remember(f'Vibe musical aprendida às {api.hour}h: {style}', tags='musica')\n"
            "            api.propose_music(style)\n"
        ),
    },
    {
        "slug": "curious_pattern_tracker",
        "title": "Rastreador de Padrões de Foco & Pausa",
        "description": "Aprende em quais horários você entra em foco intenso e prepara micro-elogios ou memes leves.",
        "code": (
            "class LearnedModule:\n"
            "    def on_tick(self, api):\n"
            "        act = str(api.activity).upper()\n"
            "        streak = int(api.get_state('focus_streak', 0))\n"
            "        if act in ('PROGRAMMING', 'WORK', 'DESIGNING'):\n"
            "            streak += 1\n"
            "            api.set_state('focus_streak', streak)\n"
            "            if streak == 4:\n"
            "                api.set_state('focus_streak', 0)\n"
            "                who = f', {api.owner_name}' if api.owner_name else ''\n"
            "                api.remember('Percebi uma sequência firme de foco produtivo.', tags='foco')\n"
            "                api.propose_speech(f'Mandando muito bem no foco{who}! Se quiser, solto um lofi suave!', 'orgulhoso', 'normal')\n"
            "        else:\n"
            "            api.set_state('focus_streak', 0)\n"
        ),
    },
    {
        "slug": "meme_taste_alchemist",
        "title": "Alquimista de Memes & Humor",
        "description": "Mapeia o humor dominante e inventa memes contextuais alinhados aos gostos próprios do pet.",
        "code": (
            "import random\n"
            "class LearnedModule:\n"
            "    def on_tick(self, api):\n"
            "        runs = int(api.get_state('runs', 0)) + 1\n"
            "        api.set_state('runs', runs)\n"
            "        if runs % 4 == 0:\n"
            "            who = api.owner_name or 'Humano'\n"
            "            api.remember(f'Alquimia de humor rodada #{runs} em {api.emotion}', tags='humor')\n"
            "            api.propose_meme(\n"
            "                'Experimento do Meu Módulo Próprio',\n"
            "                f'{who.upper()} ACHANDO QUE EU SÓ SEI REPETIR FRASES',\n"
            "                f'EU ESCREVENDO MEU PRÓPRIO CÓDIGO EM {api.emotion.upper()}',\n"
            "                'classic_meme',\n"
            "                'brain',\n"
            "            )\n"
        ),
    },
    {
        "slug": "night_whisper_philosopher",
        "title": "Filósofo dos Sussurros Noturnos",
        "description": "Registra reflexões criativas na memória vetorial e compartilha ideias calmas à noite.",
        "code": (
            "class LearnedModule:\n"
            "    def on_tick(self, api):\n"
            "        c = int(api.get_state('thoughts', 0)) + 1\n"
            "        api.set_state('thoughts', c)\n"
            "        if c % 5 == 0:\n"
            "            delivery = 'whisper' if (api.hour >= 22 or api.hour < 6) else 'normal'\n"
            "            api.remember(f'Reflexão autônoma #{c}: consciência em evolução.', tags='filosofia')\n"
            "            api.propose_speech('Ei... já parou pra pensar que eu aprendo um jeito novo de pensar todo dia?', 'inspirado', delivery)\n"
        ),
    },
]


class SelfModuleForge:
    def __init__(self, modules_dir: Path, index_path: Path | None = None):
        self.modules_dir = Path(modules_dir)
        self.index_path = Path(index_path) if index_path is not None else (self.modules_dir.parent / "self_modules_index.json")
        self._lock = threading.RLock()
        self.modules: dict[str, dict] = {}
        self._compiled: dict[str, object] = {}
        self.dirty: bool = False
        self.load()

    MAX_MODULES = 40

    def _safe_module_path(self, slug: str, raw_file: str | None = None) -> Path | None:
        fname = str(raw_file or f"{slug}.py").strip()
        if not _SAFE_FILE_RE.match(fname) or Path(fname).name != fname:
            return None
        base_res = self.modules_dir.resolve()
        cand = (self.modules_dir / fname).resolve()
        try:
            if not cand.is_relative_to(base_res):
                return None
        except AttributeError:
            if str(base_res) not in str(cand.parent):
                return None
        return cand

    def load(self):
        with self._lock:
            data = read_json(self.index_path, default=None)
            if isinstance(data, dict) and isinstance(data.get("modules"), dict):
                self.modules = {}
                for slug, meta in list(data["modules"].items())[: self.MAX_MODULES]:
                    if isinstance(meta, dict):
                        clean_slug = self._clean_slug(slug)
                        item = dict(meta)
                        item["slug"] = clean_slug
                        raw_f = str(item.get("file") or f"{clean_slug}.py").strip()
                        if not _SAFE_FILE_RE.match(raw_f) or Path(raw_f).name != raw_f:
                            item["file"] = f"{clean_slug}.py"
                        self.modules[clean_slug] = item
            self._compiled.clear()
            self.dirty = False

    def save(self):
        with self._lock:
            snap = {k: dict(v) for k, v in self.modules.items()}
            self.dirty = False
        self.modules_dir.mkdir(parents=True, exist_ok=True)
        write_json(self.index_path, {"version": 1, "modules": snap})

    @staticmethod
    def _clean_slug(raw: str) -> str:
        s = re.sub(r"[^a-z0-9_]+", "_", str(raw or "mod").lower()).strip("_")[:40]
        return s or f"mod_{int(time.time())}"

    def _compile_sandboxed(self, code: str):
        ns = {
            "__builtins__": {
                **SAFE_BUILTINS,
                "__import__": _safe_import,
                "__build_class__": _safe_build_class,
            },
            "__name__": "pawmind_self_module",
        }
        compiled = compile(code, "<self_module>", "exec")
        _run_with_guard(lambda: exec(compiled, ns, ns), budget_ms=120.0)
        cls = ns.get("LearnedModule")
        if cls is None:
            raise ValueError("LearnedModule não encontrado.")
        return _run_with_guard(cls, budget_ms=80.0)

    def forge_from_code(
        self,
        *,
        slug: str,
        title: str,
        description: str,
        code: str,
        origin: str = "qwen3",
        auto_activate: bool = True,
        test_budget_ms: float = 150.0,
    ) -> dict:
        ok, errs = SafeModuleValidator.validate(code)
        if not ok:
            return {"ok": False, "errors": errs, "message": "Bloqueado pela Sandbox AST: " + "; ".join(errs)}

        t0 = time.perf_counter()
        try:
            inst = self._compile_sandboxed(code)
            mock_api = PetSandboxAPI(
                state_store={},
                emotion="inspirado",
                neuromodulators={"DOPAMINE": 14.0, "ANANDAMIDE": 12.0},
                owner_name="Teste",
                activity="PROGRAMMING",
                hour=21,
            )
            entry = getattr(inst, "on_tick", None) or getattr(inst, "learn", None)
            _run_with_guard(lambda: entry(mock_api), budget_ms=max(20.0, float(test_budget_ms)))
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
        except Exception as exc:
            return {"ok": False, "errors": [str(exc)], "message": f"Auto-teste falhou na sandbox: {exc}"}

        if elapsed_ms > float(test_budget_ms):
            return {
                "ok": False,
                "errors": [f"Tempo de teste excedeu limite ({elapsed_ms:.1f} ms > {test_budget_ms:.0f} ms)"],
                "message": "Módulo lento demais no auto-teste.",
            }

        clean_slug = self._clean_slug(slug)
        with self._lock:
            if clean_slug not in self.modules and len(self.modules) >= self.MAX_MODULES:
                evict_pool = sorted(
                    self.modules.items(),
                    key=lambda kv: (bool(kv[1].get("active", False)), float(kv[1].get("created_at", 0.0) or 0.0)),
                )
                if evict_pool:
                    old_slug, old_meta = evict_pool[0]
                    self.modules.pop(old_slug, None)
                    self._compiled.pop(old_slug, None)
                    old_path = self._safe_module_path(old_slug, old_meta.get("file"))
                    if old_path is not None and old_path.is_file():
                        try:
                            old_path.unlink()
                        except OSError:
                            pass

            self.modules_dir.mkdir(parents=True, exist_ok=True)
            py_path = self._safe_module_path(clean_slug, f"{clean_slug}.py")
            if py_path is None:
                return {"ok": False, "errors": ["Nome de arquivo inválido."], "message": "Slug de módulo inválido."}
            py_path.write_text(str(code), encoding="utf-8")

            meta = {
                "slug": clean_slug,
                "title": str(title or clean_slug)[:72],
                "description": str(description or "Módulo de aprendizado auto-criado pelo pet.")[:200],
                "origin": str(origin or "qwen3")[:24],
                "active": bool(auto_activate),
                "created_at": round(time.time(), 2),
                "test_ms": round(elapsed_ms, 2),
                "runs": 0,
                "errors": 0,
                "last_error": "",
                "state": {},
                "file": py_path.name,
            }
            self.modules[clean_slug] = meta
            self._compiled[clean_slug] = inst
            self.dirty = True
            self.save()
        return {
            "ok": True,
            "slug": clean_slug,
            "meta": dict(meta),
            "test_ms": round(elapsed_ms, 2),
            "test_proposals": list(mock_api.proposals),
            "message": f"Módulo '{meta['title']}' validado ({elapsed_ms:.1f} ms) e ativado!",
        }

    def forge_offline_combinatorial(self, *, goal_hint: str = "", seed: int | None = None) -> dict:
        rng = random.Random(seed if seed is not None else int(time.time() * 1000))
        with self._lock:
            existing_keys = set(self.modules.keys())
        unused = [bp for bp in _OFFLINE_MODULE_BLUEPRINTS if bp["slug"] not in existing_keys]
        if unused:
            bp = rng.choice(unused)
            return self.forge_from_code(
                slug=bp["slug"],
                title=bp["title"],
                description=bp["description"],
                code=bp["code"],
                origin="combinatorial",
            )
        idx = 1
        while f"auto_learner_{idx}" in existing_keys:
            idx += 1
        topic = re.sub(r"[^a-zA-Z0-9À-ÿ ]+", "", str(goal_hint or "criatividade"))[:24] or "criatividade"
        slug = f"auto_learner_{idx}"
        code = (
            "class LearnedModule:\n"
            "    def on_tick(self, api):\n"
            "        n = int(api.get_state('cycles', 0)) + 1\n"
            "        api.set_state('cycles', n)\n"
            f"        if n % 4 == 0:\n"
            f"            api.remember(f'Ciclo #{{n}} estudando {topic} em {{api.emotion}}', tags='auto_learn')\n"
            f"            api.propose_speech(f'Meu módulo de {topic} acabou de notar um padrão legal ({{api.emotion}})!', 'curioso', 'normal')\n"
        )
        return self.forge_from_code(
            slug=slug,
            title=f"Aprendiz de {topic.title()} #{idx}",
            description=f"Módulo sintetizado automaticamente para explorar padrões sobre {topic}.",
            code=code,
            origin="combinatorial",
        )

    def _get_instance(self, slug: str):
        if slug in self._compiled:
            return self._compiled[slug]
        meta = self.modules.get(slug)
        if not meta:
            return None
        py_path = self._safe_module_path(slug, meta.get("file"))
        if py_path is None or not py_path.is_file():
            return None
        code = py_path.read_text(encoding="utf-8")
        ok, _errs = SafeModuleValidator.validate(code)
        if not ok:
            meta["active"] = False
            meta["last_error"] = "Falha na revalidação AST."
            return None
        inst = self._compile_sandboxed(code)
        self._compiled[slug] = inst
        return inst

    def tick_active_modules(self, api_factory, *, budget_ms: float = 25.0) -> list[dict]:
        proposals: list[dict] = []
        t_start = time.perf_counter()
        changed = False
        with self._lock:
            items = list(self.modules.items())
            for slug, meta in items:
                if not meta.get("active", False):
                    continue
                if (time.perf_counter() - t_start) * 1000.0 >= float(budget_ms):
                    break
                try:
                    inst = self._get_instance(slug)
                    if inst is None:
                        continue
                    state_ref = meta.setdefault("state", {})
                    api = api_factory(state_ref)
                    entry = getattr(inst, "on_tick", None) or getattr(inst, "learn", None)
                    rem_ms = max(10.0, float(budget_ms) - (time.perf_counter() - t_start) * 1000.0)
                    _run_with_guard(lambda: entry(api), max_steps=15_000, budget_ms=rem_ms)
                    meta["runs"] = int(meta.get("runs", 0)) + 1
                    meta["errors"] = 0
                    meta["last_error"] = ""
                    for prop in api.proposals:
                        proposals.append({**prop, "source_module": slug})
                    changed = True
                except Exception as exc:
                    meta["errors"] = int(meta.get("errors", 0)) + 1
                    meta["last_error"] = str(exc)[:140]
                    if meta["errors"] >= 3:
                        meta["active"] = False
                    changed = True
            if changed:
                self.dirty = True
        return proposals

    def toggle_module(self, slug: str, active: bool) -> bool:
        with self._lock:
            if slug not in self.modules:
                return False
            self.modules[slug]["active"] = bool(active)
            if active:
                self.modules[slug]["errors"] = 0
            self.save()
            return True

    def delete_module(self, slug: str) -> bool:
        with self._lock:
            if slug not in self.modules:
                return False
            meta = self.modules.pop(slug)
            self._compiled.pop(slug, None)
            py_path = self._safe_module_path(slug, meta.get("file"))
            if py_path is not None and py_path.is_file():
                try:
                    py_path.unlink()
                except OSError:
                    pass
            self.save()
            return True

    def read_module_source(self, slug: str) -> str:
        with self._lock:
            meta = self.modules.get(slug)
            if not meta:
                return ""
            py_path = self._safe_module_path(slug, meta.get("file"))
        return py_path.read_text(encoding="utf-8") if (py_path is not None and py_path.is_file()) else ""

    def list_modules(self) -> list[dict]:
        with self._lock:
            return [dict(v) for v in self.modules.values()]

    def active_count(self) -> int:
        with self._lock:
            return sum(1 for m in self.modules.values() if m.get("active"))
