from __future__ import annotations

import json
import os
from pathlib import Path
import random
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

from pawmind import config
from pawmind.core.character_memes import (
    BUILTIN_CHARACTER_IDS,
    EMOTION_FOLDERS,
    character_image_plan,
    get_character_meme_catalog,
)
from pawmind.core.character_play import (
    PLAY_CATEGORIES,
    build_image_play_card,
    get_character_play_catalog,
)
from pawmind.core.interactive_cards import generate_interactive_card, resolve_card_choice
from pawmind.core.meme_engine import MEME_TEMPLATES, STICKER_CATALOG, MemeEngine
from pawmind.paths import Paths
from pawmind.world.meme_card import PetMemeCard

REPO_ROOT = Path(__file__).resolve().parents[2]


def _qapp():
    return QApplication.instance() or QApplication([])


def test_all_characters_have_200_unique_memes_and_zero_overlap():
    global_sigs: set[tuple[str, str, str, str]] = set()
    for pid in BUILTIN_CHARACTER_IDS:
        catalog = get_character_meme_catalog(pid)
        assert len(catalog) >= 200, f"{pid} has only {len(catalog)} memes"
        sigs = {(m["template"], m["title"], m["top"], m["bottom"]) for m in catalog}
        assert len(sigs) == len(catalog), f"duplicate memes inside {pid}"
        assert not (global_sigs & sigs), f"cross-character meme overlap for {pid}"
        global_sigs |= sigs
        templates_seen = {m["template"] for m in catalog}
        assert templates_seen == set(MEME_TEMPLATES), f"{pid} missing templates: {set(MEME_TEMPLATES) - templates_seen}"
        for m in catalog:
            assert m["sticker"] in STICKER_CATALOG
            assert m["pet_id"] == pid


def test_all_characters_have_100_unique_plays_and_zero_overlap():
    global_qs: set[tuple[str, str]] = set()
    for pid in BUILTIN_CHARACTER_IDS:
        catalog = get_character_play_catalog(pid)
        assert len(catalog) >= 100, f"{pid} has only {len(catalog)} plays"
        qs = {(p["kind"], p["question"]) for p in catalog}
        assert len(qs) == len(catalog), f"duplicate plays inside {pid}"
        assert not (global_qs & qs), f"cross-character play overlap for {pid}"
        global_qs |= qs
        cats_seen = {p["kind"] for p in catalog}
        assert cats_seen == set(PLAY_CATEGORIES)
        for p in catalog:
            assert len(p["options"]) >= 2


def test_all_characters_have_100_real_webp_images_desktop_and_android():
    _qapp()
    paths = Paths()
    for pid in BUILTIN_CHARACTER_IDS:
        plan = character_image_plan(pid, per_folder=10)
        assert len(plan) == 100
        assert len({x["meme"]["id"] for x in plan}) == 100
        desk_dir = REPO_ROOT / "desktop" / "pets" / pid / "memes"
        and_dir = REPO_ROOT / "android" / "pets" / pid / "memes"
        desk_files = sorted(desk_dir.rglob("*.webp"))
        and_files = sorted(and_dir.rglob("*.webp"))
        assert len(desk_files) == 100, f"{pid} desktop images: {len(desk_files)}"
        assert len(and_files) == 100, f"{pid} android images: {len(and_files)}"
        for folder in EMOTION_FOLDERS:
            assert len(list((desk_dir / folder).glob("*.webp"))) == 10
        pm = QPixmap(str(desk_files[0]))
        assert not pm.isNull()
        assert pm.width() == 300 and pm.height() == 300
        warnings = config.check_assets(paths.conteudo(pid))
        assert not any("memes" in w.lower() for w in warnings), f"unexpected meme warning for {pid}: {warnings}"


def test_meme_engine_create_invent_and_persist_memes_and_plays(tmp_path):
    state_file = tmp_path / "meme_state.json"
    bundled = REPO_ROOT / "desktop" / "pets" / "luke" / "memes"
    eng = MemeEngine(state_file, memes_dir=tmp_path / "memes", pet_id="luke", bundled_memes_dir=bundled)
    base_m = eng.base_catalog_count()
    base_p = eng.base_play_count()
    assert base_m >= 200
    assert base_p >= 100
    assert eng.image_pack_count() == 100

    spec_u = eng.create_meme(
        title="Meu Meme do Luke",
        top="COLEIRA ROSA ATIVADA",
        bottom="100% FOFURA CONFIRMADA!",
        template="classic_meme",
        sticker="heart",
        pet_name="Luke",
        owner_name="Bernardo",
    )
    assert spec_u["pet_id"] == "luke"
    assert eng.custom_meme_count() == 1
    assert eng.catalog_count() == base_m + 1

    spec_inv = eng.invent_new_meme(pet_name="Luke", owner_name="Bernardo", emotion="feliz", rng=random.Random(42))
    assert spec_inv["created_by"] == "pet"
    assert eng.custom_meme_count() == 2

    u_play = eng.create_custom_play(
        "Desafio das Bolhas",
        "Quantas bolhas o Luke estoura em 5s?",
        ["10 bolhas", "50 bolhas", "Infinitas"],
        category="play_challenge",
    )
    assert u_play is not None
    inv_play = eng.invent_new_play(owner_name="Bernardo", rng=random.Random(7))
    assert inv_play["created_by"] == "pet"
    assert eng.custom_play_count() == 2

    eng2 = MemeEngine(state_file, memes_dir=tmp_path / "memes", pet_id="luke", bundled_memes_dir=bundled)
    assert eng2.custom_meme_count() == 2
    assert eng2.custom_play_count() == 2
    assert eng2.catalog_count() == base_m + 2
    assert eng2.play_catalog_count() == base_p + 2

    img_res = eng2.pick_play_image(emotion="feliz", pet_name="Luke", owner_name="Bernardo", rng=random.Random(9))
    assert img_res is not None
    img_spec, img_info = img_res
    assert img_spec["template"] == "local_image"
    assert Path(img_spec["image_path"]).is_file()
    img_card = build_image_play_card("luke", img_info, owner_name="Bernardo", rng=random.Random(9))
    assert img_card["kind"] == "image_play"
    assert len(img_card["options"]) == 3


def test_interactive_cards_and_meme_card_widget_render(tmp_path):
    _qapp()
    rng = random.Random(123)
    for cat in PLAY_CATEGORIES:
        card = generate_interactive_card(kind=cat, pet_id="delphy", owner_name="Bernardo", rng=rng)
        assert card["kind"] == cat
        res = resolve_card_choice(card, card["options"][0]["id"], owner_name="Bernardo", rng=rng)
        assert res["ok"] is True
        assert res["reply"]

    art_dir = REPO_ROOT / "desktop" / "assets" / "art"
    bundled = REPO_ROOT / "desktop" / "pets" / "palacio" / "memes"
    eng = MemeEngine(tmp_path / "m.json", memes_dir=tmp_path / "u", pet_id="palacio", bundled_memes_dir=bundled)
    widget = PetMemeCard(save_dir=tmp_path / "saved", art_dir=art_dir, pet_id="palacio")
    for tpl in ("classic_meme", "breaking_news", "pixel_art_canvas", "vector_doodle", "local_image"):
        spec = eng.generate_contextual_meme(pet_name="Palacio", owner_name="Bernardo", template=tpl, rng=rng)
        widget.present(spec)
        grab = widget._canvas.grab()
        assert not grab.isNull()
    widget.close()


def test_android_brain_meme_and_play_apis(tmp_path):
    and_py = str(REPO_ROOT / "android" / "app" / "src" / "main" / "python")
    if and_py not in sys.path:
        sys.path.insert(0, and_py)
    import android_brain

    mem = tmp_path / "android_mem"
    mem.mkdir(parents=True, exist_ok=True)
    st = json.loads(android_brain.free_expression_api(str(mem), "stats", json.dumps({"pet_id": "dokkie"})))
    assert st["ok"] is True
    assert st["total_memes"] >= 200
    assert st["images"] >= 100
    assert st["total_plays"] >= 100

    inv = json.loads(android_brain.free_expression_api(str(mem), "invent_meme", json.dumps({"pet_id": "dokkie", "pet_name": "Dokkie"})))
    assert inv["ok"] is True
    assert inv["custom_memes"] == 1

    img_p = json.loads(android_brain.free_expression_api(str(mem), "play_image", json.dumps({"pet_id": "dokkie", "pet_name": "Dokkie"})))
    assert img_p["ok"] is True
    assert img_p["meme"]["asset_image"].startswith("pets/dokkie/memes/")
    assert img_p["card"]["kind"] == "image_play"

    c_play = json.loads(
        android_brain.interactive_card_api(
            str(mem),
            "create_play",
            json.dumps({
                "pet_id": "dokkie",
                "title": "Corrida na Neve",
                "question": "Qual rota o Dokkie pega?",
                "options": ["Montanha", "Parque"],
            }),
        )
    )
    assert c_play["ok"] is True
    assert c_play["total_plays"] >= 106
