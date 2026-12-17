from __future__ import annotations

import ast
import io
import os
import re
import subprocess
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATH_PARTS = (
    "/memory/",
    "memory/",
    "memory_backup_",
    "dados_portateis/",
    "cuda_runtime/",
    "voices/",
    "treinamento de voz/",
    ".venv_voice_ai/",
    ".hf_cache/",
    "custom_pets/",
    "self_modules/",
    "releases/",
    "backups/",
    "backup/",
    "dist/",
    "build/",
    ".gradle/",
    "executáveis/",
    "executaveis/",
    "models/",
    "build_v",
    ".venv/",
    "venv/",
    "__pycache__/",
)

FORBIDDEN_BASENAMES = {
    "nervous.json",
    "episodes.jsonl",
    "vector_memory.json",
    "vector_memory.npz",
    "drives.json",
    "progression.json",
    "appearance.json",
    "inventory.json",
    "plus_prefs.json",
    "permissions.json",
    "preferences.json",
    "registry.json",
    "reminders.json",
    "assistant_state.json",
    "routine.json",
    "self_identity.json",
    "self_modules_index.json",
    "timeline.csv",
    "daily_reports.json",
    "shop.json",
    "care.json",
    "protest.json",
    "sad_protest.json",
    "conditioning.json",
    "castigo.json",
    "meme_state.json",
    "ai_chat.json",
    "news_cache.json",
    "weather_cache.json",
    "panels.json",
    "local.properties",
    ".env",
}

FORBIDDEN_EXTS = {
    ".jks", ".keystore", ".pem", ".key", ".p12", ".pfx", ".crt", ".cer", ".b64",
    ".kdbx", ".secret", ".secrets", ".bak", ".exe", ".msi", ".apk", ".aab",
    ".zip", ".rar", ".7z", ".tar", ".gz", ".db", ".sqlite", ".sqlite3", ".log",
    ".safetensors", ".onnx", ".ckpt", ".pt", ".pth", ".bin", ".wav", ".mp3", ".ogg",
}

FORBIDDEN_SUFFIXES = (
    ".db-wal", ".db-shm", ".db-journal",
    ".sqlite-wal", ".sqlite-shm", ".sqlite-journal",
    ".corrompido",
)

SECRET_PATTERNS = (
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"gho_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"dpapi:[A-Za-z0-9+/=]{24,}"),
    re.compile(r"cm_app_[A-Za-z0-9_-]{16,}"),
    re.compile(r"CENTRAL_APP_TOKEN[ \t]*=[ \t]*[^\s#\"']{8,}"),
    re.compile(r"BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY"),
)


def _active_secret_patterns() -> tuple[re.Pattern, ...]:
    extra_raw = os.environ.get("PAWMIND_AUDIT_EXTRA_PATTERNS", "").strip()
    if not extra_raw:
        return SECRET_PATTERNS
    extra: list[re.Pattern] = []
    for piece in extra_raw.split(";"):
        p = piece.strip()
        if p:
            try:
                extra.append(re.compile(p))
            except re.error:
                pass
    return SECRET_PATTERNS + tuple(extra)


def _git_files(repo: Path) -> list[str]:
    raw_t = subprocess.check_output(["git", "-c", "core.quotepath=false", "ls-files", "-z"], cwd=repo)
    raw_u = subprocess.check_output(["git", "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard", "-z"], cwd=repo)
    tracked = raw_t.decode("utf-8", errors="surrogateescape").split("\0")
    untracked = raw_u.decode("utf-8", errors="surrogateescape").split("\0")
    seen: set[str] = set()
    out: list[str] = []
    for p in tracked + untracked:
        norm = p.replace("\\", "/").strip()
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def audit_repository(repo: Path = ROOT, *, check_comments: bool = True) -> list[str]:
    issues: list[str] = []
    files = _git_files(repo)

    for rel in files:
        low = rel.lower()
        base = Path(rel).name.lower()
        ext = Path(rel).suffix.lower()

        if any(part.lower() in low for part in FORBIDDEN_PATH_PARTS):
            issues.append(f"MEMORIA_OU_BUILD_PROIBIDO: {rel}")
            continue
        is_env_secret = (base == ".env") or (base.startswith(".env.") and base != ".env.example")
        if is_env_secret or base in FORBIDDEN_BASENAMES or (base.startswith("cognitive_v") and base.endswith(".json")) or base.endswith("_nervous.json"):
            issues.append(f"ARQUIVO_DE_MEMORIA_PROIBIDO: {rel}")
            continue
        if ext in FORBIDDEN_EXTS or any(base.endswith(sfx) for sfx in FORBIDDEN_SUFFIXES) or ".corrompido" in base:
            issues.append(f"BINARIO_OU_SEGREDO_PROIBIDO: {rel}")
            continue

        fp = repo / rel
        if not fp.is_file() or fp.stat().st_size > 2_000_000:
            continue
        if ext in (".png", ".jpg", ".jpeg", ".ico", ".webp", ".gif", ".b64", ".jar"):
            continue

        try:
            src = fp.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        for pat in _active_secret_patterns():
            if pat.search(src):
                issues.append(f"SEGREDO_DETECTADO em {rel}: {pat.pattern}")

        if check_comments and ext == ".py":
            try:
                for tok in tokenize.generate_tokens(io.StringIO(src).readline):
                    if tok.type == tokenize.COMMENT:
                        issues.append(f"PY_COMENTARIO em {rel}:{tok.start[0]}")
                        break
                tree = ast.parse(src)
                for node in ast.walk(tree):
                    if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                        if ast.get_docstring(node) is not None:
                            issues.append(f"PY_DOCSTRING em {rel}:{getattr(node, 'lineno', 1)}")
                            break
            except Exception as exc:
                issues.append(f"PY_SYNTAX_ERR em {rel}: {exc}")
        elif check_comments and ext == ".java":
            stripped = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '""', src)
            m = re.search(r"//[^\n]*|/\*[\s\S]*?\*/", stripped)
            if m:
                ln = stripped[: m.start()].count("\n") + 1
                issues.append(f"JAVA_COMENTARIO em {rel}:{ln}")

    return issues


def main() -> int:
    issues = audit_repository(ROOT, check_comments=True)
    if issues:
        print(f"[AUDIT-FAIL] {len(issues)} problema(s) encontrado(s):")
        for item in issues[:40]:
            print("  -", item)
        return 1
    files = _git_files(ROOT)
    print(f"[AUDIT-OK] {len(files)} arquivos verificados: 0 memorias aprendidas, 0 segredos, 0 comentarios/docstrings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
