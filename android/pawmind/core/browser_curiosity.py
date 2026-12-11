from __future__ import annotations

from collections import deque
import random
from urllib.parse import quote_plus, urlparse

ALLOWED_SEARCH_HOSTS = frozenset({
    "www.google.com",
    "www.youtube.com",
    "pt.wikipedia.org",
})

SEARCH_ENGINES: dict[str, tuple[str, str]] = {
    "google": ("https://www.google.com/search?q=", "Google"),
    "youtube": ("https://www.youtube.com/results?search_query=", "YouTube"),
    "wikipedia": ("https://pt.wikipedia.org/w/index.php?search=", "Wikipédia"),
}

GAME_PROCESS_HINTS: tuple[str, ...] = (
    "valorant",
    "riotclient",
    "league of legends",
    "leagueclient",
    "cs2",
    "csgo",
    "dota2",
    "fortnite",
    "epicgameslauncher",
    "minecraft",
    "javaw_mc",
    "robloxplayerbeta",
    "genshinimpact",
    "starrail",
    "zenlesszonezero",
    "cyberpunk2077",
    "eldenring",
    "gta5",
    "gtav",
    "fivem",
    "rdr2",
    "baldur",
    "bg3",
    "helldivers",
    "palworld",
    "terraria",
    "stardew valley",
    "hollow_knight",
    "celeste",
    "hades",
    "overwatch",
    "r5apex",
    "apex",
    "cod.exe",
    "warzone",
    "destiny2",
    "warframe",
    "ffxiv",
    "wow.exe",
    "diablo",
    "pathofexile",
    "rocketleague",
    "eafc",
    "fifa",
    "forza",
    "beamng",
    "eurotrucks2",
    "ats.exe",
    "sims4",
    "ts4_",
    "factorio",
    "satisfactory",
    "rimworld",
    "civilization",
    "witcher3",
    "skyrim",
    "fallout",
    "starfield",
    "doom",
    "monsterhunter",
    "residentevil",
    "re4",
    "silenthill",
    "deadbydaylight",
    "phasmophobia",
    "lethal company",
    "among us",
    "fallguys",
    "brawlhalla",
    "streetfighter",
    "tekken",
    "mk1",
    "osu!",
    "retroarch",
    "dolphin",
    "pcsx2",
    "rpcs3",
    "yuzu",
    "ryujinx",
    "cemu",
    "ppsspp",
    "win64-shipping",
    "win32-shipping",
    "unityplayer",
)

CHARACTER_CURIOSITY_TOPICS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "palacio": (
        ("receita pizza artesanal caseira fácil", "google", "Bateu vontade de pesquisar uma receita de pizza artesanal!"),
        ("melhores fichas e ideias de campanha D&D 5e", "google", "Tô curioso pra ver umas ideias de campanha de D&D!"),
        ("curiosidades sobre guaxinins engraçados", "youtube", "Vou procurar uns primos guaxinins aprontando no YouTube!"),
        ("melhores praias paradisíacas do Brasil", "google", "Fiquei sonhando com praia e sol... deixa eu dar uma olhada!"),
        ("trilha sonora rpg medieval lo-fi", "youtube", "Fiquei curioso numa trilha de taverna RPG!"),
        ("história dos videogames retrô 16 bits", "wikipedia", "Bateu curiosidade sobre jogos retrô clássicos!"),
        ("fatos curiosos sobre dados RPG d20", "google", "Deixa eu pesquisar uma curiosidade nerd sobre dados d20!"),
        ("melhores jogos cooperativos indie para amigos", "google", "Fiquei curioso pra descobrir uns jogos legais pra jogar com amigos!"),
    ),
    "lupy": (
        ("synthwave neon playlist 140 bpm", "youtube", "Bateu curiosidade musical — vou procurar uma vibe synthwave!"),
        ("como funcionam sintetizadores analógicos clássicos", "wikipedia", "Fiquei curioso sobre a história dos sintetizadores analógicos!"),
        ("melhores plugins grátis de produção musical", "google", "Deixa eu pesquisar umas novidades de estúdio musical!"),
        ("lo-fi beats futuristas para programar", "youtube", "Vou procurar umas batidas novas pra inspirar meu estúdio!"),
        ("história da música eletrônica cyberpunk", "wikipedia", "Fiquei curioso sobre as raízes da música eletrônica!"),
        ("visualizador de áudio neon retrô", "youtube", "Bateu curiosidade de ver uns visuais neon sincronizados no beat!"),
        ("dicas de mixagem e equalização para iniciantes", "google", "Tô estudando som — vou dar uma pesquisada em equalização!"),
        ("melhores trilhas sonoras de jogos synthwave", "youtube", "Deixa eu procurar umas trilhas synthwave épicas!"),
    ),
    "dokkie": (
        ("vídeos fofos de husky siberiano brincando na neve", "youtube", "Au-au! Fiquei curioso pra ver outros huskies correndo na neve!"),
        ("aurora boreal ao vivo paisagens árticas", "youtube", "Quero olhar a aurora boreal brilhando no céu!"),
        ("curiosidades incríveis sobre cães husky siberiano", "wikipedia", "Deixa eu pesquisar fatos legais sobre huskies!"),
        ("truques divertidos para ensinar a cachorros", "google", "Fiquei curioso pra aprender um truque novo de Good Boy!"),
        ("parques mais bonitos do mundo para caminhar", "google", "Bateu saudade de correr no parque — vou dar uma espiada!"),
        ("sons relaxantes de lareira e neve caindo", "youtube", "Quero ver uma cabana quentinha com neve lá fora!"),
        ("raças de cães mais amigáveis e leais", "google", "Deixa eu conferir se Husky tá em primeiro lugar de Good Boy!"),
        ("curiosidades sobre estrelas e constelações no inverno", "wikipedia", "Fiquei curioso olhando pro céu noturno!"),
    ),
    "delphy": (
        ("dicas de calibração impressora 3D 3DBenchy", "google", "Deixa eu pesquisar umas dicas de calibração pro meu Benchy 3D!"),
        ("receitas criativas de bolo confeitado artesanal", "google", "Bateu inspiração na cozinha — vou buscar uma receita de bolo!"),
        ("modelos incríveis para imprimir em 3D grátis", "google", "Fiquei curiosa pra ver projetos legais de impressão 3D!"),
        ("arte latte em café espresso passo a passo", "youtube", "Quero pesquisar como fazer latte art caprichado!"),
        ("curiosidades sobre raposas na natureza", "wikipedia", "Bateu curiosidade sobre fatos incríveis de raposas!"),
        ("técnicas de design industrial e prototipagem rápida", "wikipedia", "Modo maker ativado — vou ler sobre prototipagem 3D!"),
        ("organização criativa de ateliê e bancada maker", "google", "Tô buscando inspiração pra deixar a bancada impecável!"),
        ("sobremesas francesas clássicas fáceis de fazer", "youtube", "Fiquei com vontade de explorar receitas de confeitaria!"),
    ),
    "luke": (
        ("arte futurista cyberpunk cidade neon chuva", "google", "Bateu curiosidade cyber! Vou procurar artes futuristas de cidades neon!"),
        ("animações cyberpunk neon futuristas 4k", "youtube", "Quero ver uns visuais futuristas cyberpunk brilhando!"),
        ("curiosidades sobre nebulosas e galáxias coloridas", "wikipedia", "Fiquei curioso sobre as estrelas e nebulosas do espaço!"),
        ("conceitos de cidades futuristas e hologramas", "google", "Deixa eu pesquisar ideias incríveis de tecnologia holográfica!"),
        ("dragões mitológicos e criaturas aladas curiosidades", "wikipedia", "Vou pesquisar histórias legais de dragões pelo mundo!"),
        ("música ambiente cyberpunk espacial relaxante", "youtube", "Fiquei curioso numa trilha espacial futurista pra voar nas nuvens!"),
        ("bolhas de sabão gigantes em câmera lenta", "youtube", "Quero ver bolhas coloridas brilhando em câmera lenta!"),
        ("invenções futuristas reais que parecem ficção científica", "google", "Tô curioso pra saber que tecnologias futuristas já existem hoje!"),
    ),
}


def build_safe_search_url(query: str, engine: str = "google") -> str:
    clean_q = " ".join(str(query or "").replace("\n", " ").replace("\r", " ").split())[:120].strip()
    if not clean_q:
        return ""
    eng = str(engine or "google").strip().lower()
    if eng not in SEARCH_ENGINES:
        eng = "google"
    base_url, _label = SEARCH_ENGINES[eng]
    url = base_url + quote_plus(clean_q)
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc not in ALLOWED_SEARCH_HOSTS:
        return ""
    return url


_EXACT_GAME_STEMS: frozenset[str] = frozenset({
    "valorant",
    "valorant-win64-shipping",
    "cs2",
    "csgo",
    "dota2",
    "fortniteclient-win64-shipping",
    "minecraft",
    "minecraftlauncher",
    "robloxplayerbeta",
    "genshinimpact",
    "starrail",
    "zenlesszonezero",
    "cyberpunk2077",
    "eldenring",
    "gta5",
    "gtav",
    "fivem",
    "rdr2",
    "bg3",
    "bg3_dx11",
    "helldivers2",
    "palworld",
    "terraria",
    "stardew valley",
    "hollow_knight",
    "celeste",
    "hades",
    "hades2",
    "overwatch",
    "r5apex",
    "cod",
    "warzone",
    "destiny2",
    "warframe",
    "ffxiv",
    "ffxiv_dx11",
    "wow",
    "wowclassic",
    "rocketleague",
    "forzahorizon5",
    "beamng.drive",
    "eurotrucks2",
    "amtrucks",
    "ats",
    "factorio",
    "rimworld",
    "witcher3",
    "skyrimse",
    "skyrim",
    "starfield",
    "re4",
    "mk1",
    "mk12",
    "osu!",
    "retroarch",
    "dolphin",
    "pcsx2",
    "rpcs3",
    "yuzu",
    "ryujinx",
    "cemu",
    "ppssppwindows",
    "ppssppwindows64",
    "brawlhalla",
    "phasmophobia",
    "deadbydaylight",
    "fallguys_client_game",
})

_SUBSTRING_GAME_HINTS: tuple[str, ...] = (
    "valorant",
    "riotclient",
    "league of legends",
    "leagueclient",
    "fortnite",
    "epicgameslauncher",
    "minecraft",
    "robloxplayer",
    "genshinimpact",
    "zenlesszonezero",
    "cyberpunk2077",
    "eldenring",
    "baldur",
    "helldivers",
    "palworld",
    "stardew valley",
    "hollow_knight",
    "overwatch",
    "warzone",
    "destiny2",
    "warframe",
    "diablo",
    "pathofexile",
    "rocketleague",
    "forzahorizon",
    "eurotrucks2",
    "ts4_",
    "satisfactory",
    "civilization",
    "fallout4",
    "monsterhunter",
    "residentevil",
    "silenthill",
    "deadbydaylight",
    "phasmophobia",
    "lethal company",
    "among us",
    "streetfighter",
    "tekken",
    "win64-shipping",
    "win32-shipping",
)


def is_game_process_name(proc_name: str) -> bool:
    low = str(proc_name or "").strip().lower()
    if not low:
        return False
    base = low.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
    stem = base[:-4] if base.endswith(".exe") else base
    if stem in _EXACT_GAME_STEMS or base in _EXACT_GAME_STEMS:
        return True
    return any(hint in stem for hint in _SUBSTRING_GAME_HINTS)


def is_game_running(
    *,
    fullscreen: bool = False,
    activity: str = "IDLE",
    foreground_proc: str = "",
    running_procs: list[str] | tuple[str, ...] = (),
    vram_game: bool = False,
) -> tuple[bool, str]:
    if fullscreen:
        return True, "fullscreen"
    if str(activity or "").strip().upper() == "GAMING":
        return True, "activity_gaming"
    if vram_game:
        return True, "vram_game"
    if is_game_process_name(foreground_proc):
        return True, f"fg:{foreground_proc}"
    for p in running_procs or ():
        if is_game_process_name(p):
            return True, f"proc:{p}"
    return False, ""


class BrowserCuriosityEngine:
    def __init__(self, cooldown_range_s: tuple[float, float] = (1080.0, 1680.0)):
        self.cooldown_range_s = (float(cooldown_range_s[0]), float(cooldown_range_s[1]))
        self.last_search_at: float = 0.0
        self.next_allowed_at: float = 0.0
        self.recent_queries: deque[str] = deque(maxlen=24)
        self.total_searches: int = 0

    def can_search_now(
        self,
        now_mono: float,
        *,
        enabled: bool = True,
        fullscreen: bool = False,
        activity: str = "IDLE",
        foreground_proc: str = "",
        running_procs: list[str] | tuple[str, ...] = (),
        vram_game: bool = False,
        focus_active: bool = False,
        keyboard_active: bool = False,
        asleep: bool = False,
        castigo: bool = False,
        waiting_user: bool = False,
        force: bool = False,
        test_mode: bool = False,
    ) -> tuple[bool, str]:
        if not enabled and not force:
            return False, "disabled"
        if asleep or castigo:
            return False, "pet_unavailable"
        in_game, game_reason = is_game_running(
            fullscreen=fullscreen,
            activity=activity,
            foreground_proc=foreground_proc,
            running_procs=running_procs,
            vram_game=vram_game,
        )
        if in_game:
            return False, f"game_blocked:{game_reason}"
        if not force:
            if focus_active:
                return False, "focus_active"
            if keyboard_active:
                return False, "keyboard_active"
            if waiting_user:
                return False, "waiting_user"
            if self.next_allowed_at <= 0.0:
                init_wait = 45.0 if test_mode else 420.0
                self.next_allowed_at = now_mono + init_wait
                return False, "warmup"
            if now_mono < self.next_allowed_at:
                return False, "cooldown"
        return True, "ok"

    def pick_curiosity(
        self,
        pet_id: str,
        *,
        pet_name: str = "Pet",
        owner_name: str = "",
        self_identity=None,
        memory_topics: list[str] | tuple[str, ...] = (),
        rng=None,
    ) -> dict:
        r = rng or random
        pid = str(pet_id or "palacio").strip().lower()
        pool = list(CHARACTER_CURIOSITY_TOPICS.get(pid, CHARACTER_CURIOSITY_TOPICS["palacio"]))

        for raw_topic in list(memory_topics or ())[:4]:
            clean = " ".join(str(raw_topic or "").split())[:55].strip()
            if len(clean) >= 4:
                pool.append((f"curiosidades sobre {clean}", "google", f"Lembrei de {clean} e fiquei curioso pra pesquisar!"))

        if self_identity is not None:
            try:
                likes = []
                if hasattr(self_identity, "favorites"):
                    likes = list(self_identity.favorites(top_n=3) or ())
                elif hasattr(self_identity, "top_likes"):
                    likes = list(self_identity.top_likes(3) or ())
                for item in likes:
                    if isinstance(item, (list, tuple)):
                        label = str(item[1] if len(item) >= 3 else item[0]).strip()
                    else:
                        label = str(item).strip()
                    if len(label) >= 3 and not label.startswith(("acc:", "topic:")):
                        pool.append((f"curiosidades legais sobre {label}", "google", f"Como eu curto {label}, fui dar uma espiada no navegador!"))
            except Exception:
                pass

        fresh = [p for p in pool if p[0] not in self.recent_queries]
        chosen = r.choice(fresh if fresh else pool)
        query, engine, comment = chosen
        url = build_safe_search_url(query, engine=engine)
        tag = f", {owner_name}" if owner_name else ""
        if tag and not comment.endswith("!"):
            comment = f"{comment}{tag}"
        eng_label = SEARCH_ENGINES.get(engine, ("", "Google"))[1]
        return {
            "pet_id": pid,
            "pet_name": pet_name,
            "query": query,
            "engine": engine,
            "engine_label": eng_label,
            "url": url,
            "comment": comment,
        }

    def mark_executed(self, now_mono: float, query: str, *, test_mode: bool = False, rng=None):
        r = rng or random
        self.last_search_at = now_mono
        self.total_searches += 1
        if query:
            self.recent_queries.append(str(query))
        if test_mode:
            gap = r.uniform(55.0, 90.0)
        else:
            gap = r.uniform(self.cooldown_range_s[0], self.cooldown_range_s[1])
        self.next_allowed_at = now_mono + gap
