from __future__ import annotations

import os
import random
import time
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from pawmind.body.behavior import Behavior
from pawmind.body.pet_state import PetState
from pawmind.core.inventory import (
    ALL_PLAYABLE_TOY_IDS,
    EXTRA_TOY_IDS,
    ITEM_CATALOG,
    MUSIC_CLASH_TOYS,
    TOY_CATEGORY_LABELS,
    PetInventory,
)
from pawmind.core.pet_computer import ITEM_ALIASES
from pawmind.core.physics import Body
from pawmind.core.self_identity import AutonomousPreferenceEngine, PREFERENCE_DOMAINS
from pawmind.mind.inventory_ctl import InventoryController
from pawmind.world.toys_pack import SKETCHPAD_ARTS, create_all_toy_widgets


def _qapp():
    return QApplication.instance() or QApplication([])


def test_v160_40_toys_catalog_aliases_and_identities():
    assert len(ITEM_CATALOG) == 40
    assert len(EXTRA_TOY_IDS) == 34
    assert len(ALL_PLAYABLE_TOY_IDS) == 37
    for iid, meta in ITEM_CATALOG.items():
        assert meta["nome"]
        assert meta["descricao"]
        assert meta["categoria"] in TOY_CATEGORY_LABELS
        assert iid in ITEM_ALIASES.values()
    for tid in EXTRA_TOY_IDS:
        assert tid in PREFERENCE_DOMAINS["toys"]
    assert "mini_piano" in MUSIC_CLASH_TOYS and "music_box" in MUSIC_CLASH_TOYS
    for pid in ("palacio", "lupy", "dokkie", "delphy", "luke"):
        eng = AutonomousPreferenceEngine(pet_id=pid, seed=42)
        assert len(eng.affinities["toys"]) >= len(EXTRA_TOY_IDS)


def test_v160_autonomy_picks_toys_when_observando_or_entediado_and_rotates():
    inv = PetInventory()
    inv.set_out("ball", False)
    inv.set_out("notebook", False)
    rng = random.Random(123)

    act_obs = inv.decide_action(
        100.0,
        emotion="observando",
        energy=0.85,
        jetpack_equipped=True,
        jetpack_flying=True,
        autonomy_level="full",
        rng=rng,
    )
    assert act_obs is not None and act_obs["action"] == "take" and act_obs["item"] in ALL_PLAYABLE_TOY_IDS

    inv.set_out(act_obs["item"], True, auto=True)
    act_bored = inv.decide_action(
        200.0,
        emotion="entediado",
        energy=0.75,
        jetpack_equipped=True,
        jetpack_flying=True,
        autonomy_level="full",
        rng=rng,
    )
    assert act_bored is not None and act_bored["action"] == "take"
    assert act_bored["item"] != act_obs["item"]
    assert act_bored["reason"] == "bored_play"

    picked = set()
    t = 300.0
    for _ in range(12):
        for k in list(ALL_PLAYABLE_TOY_IDS):
            inv.set_out(k, False)
        a = inv.decide_action(
            t,
            emotion="entediado",
            energy=0.85,
            jetpack_equipped=True,
            jetpack_flying=True,
            autonomy_level="full",
            rng=rng,
        )
        t += 40.0
        if a and a["action"] == "take":
            inv.set_out(a["item"], True, auto=True)
            picked.add(a["item"])
    assert len(picked) >= 8


def test_v160_all_37_desktop_toy_widgets_render_step_and_interact():
    _qapp()
    widgets = create_all_toy_widgets(0.0, 0.0, 720.0)
    assert len(widgets) == 37
    bounds = (0.0, 0.0, 1280.0, 720.0)
    now = time.monotonic()

    for tid, w in widgets.items():
        if tid == "treat":
            w.throw_near(400.0, 500.0)
        else:
            w.spawn_at(400.0, 500.0)
        assert w.isVisible()
        if tid == "laser":
            w.step(0.016, now + 0.1, bounds, (420.0, 500.0))
        elif tid == "music_box" or tid == "disco_ball" or tid == "trampoline":
            w.step(now + 0.1)
        elif tid == "bubble_wand":
            w.step(0.016, now + 0.1, pet_xy=(400.0, 500.0))
        elif tid == "paper_plane":
            w.step(0.016, now + 0.1, bounds)
        elif tid == "yarn_ball" or tid == "treat":
            w.step(0.016, bounds)
        elif tid in ("rubber_duck", "magic_dice"):
            w.step(0.016, now + 0.1, bounds)
        elif tid != "sketchpad":
            w.step(0.016, now + 0.1, bounds, pet_xy=(420.0, 500.0))
        if hasattr(w, "interact_pet"):
            fx = w.interact_pet(400.0, 500.0)
            assert isinstance(fx, dict)
        img = QImage(w.width(), w.height(), QImage.Format_ARGB32)
        img.fill(0)
        w.render(img)
        has_alpha = any(
            img.pixelColor(x, y).alpha() > 0
            for y in range(0, w.height(), max(1, w.height() // 12))
            for x in range(0, w.width(), max(1, w.width() // 12))
        )
        assert has_alpha, f"Toy widget {tid} rendered blank"
        w.hide()
        w.close()


def test_v160_active_play_ai_steers_pet_and_interacts_with_toys():
    _qapp()
    widgets = create_all_toy_widgets(0.0, 0.0, 720.0)
    inv = PetInventory()
    inv.set_out("ball", False)
    body = Body(200.0, 680.0, 48.0, 44.0)
    body.grounded = True
    state = PetState()
    mischief = SimpleNamespace(things=[])
    behavior = Behavior(body, state, mischief)
    sound_calls = []
    plus_events = []

    fake_pet = SimpleNamespace(
        body=body,
        star_fx_enabled=True,
        emit_particles=lambda kind, n=4: None,
        start_dance=lambda d=3.0: None,
        trigger_anim=lambda name, d=1.5: None,
    )
    fake_ball = SimpleNamespace(
        body=Body(800.0, 680.0, 18.0, 18.0),
        dragging=False,
        isVisible=lambda: False,
        kick=lambda vx, vy: None,
    )
    fake_mesa = SimpleNamespace(
        sentado=False,
        escondido=True,
        caderno=SimpleNamespace(isVisible=lambda: False, x=lambda: 0, y=lambda: 0, width=lambda: 60, height=lambda: 40),
        alternar_notebook=lambda: None,
    )
    app = SimpleNamespace(
        nome="Palacio",
        inventory=inv,
        toy_widgets=widgets,
        laser_toy=widgets["laser"],
        music_box_toy=widgets["music_box"],
        treat_toy=widgets["treat"],
        pet=fake_pet,
        ball=fake_ball,
        ball_stored=True,
        mesa=fake_mesa,
        behavior=behavior,
        pet_state=state,
        asleep=False,
        fullscreen=False,
        castigo=SimpleNamespace(dentro=False),
        jetpack=SimpleNamespace(flying=False, landing=False, idle_seconds=lambda now, eq: 0.0),
        has_jetpack=lambda: False,
        toggle_jetpack=lambda *a, **kw: None,
        update_visibility=lambda: None,
        current_screen_bounds=lambda: (0.0, 0.0, 1280.0, 720.0),
        is_external_audio_playing=lambda: False,
        sound=SimpleNamespace(play=lambda name: sound_calls.append(name), play_notes=lambda n: sound_calls.append("notes")),
        drives=SimpleNamespace(energy=0.9, stimulate=lambda *a, **kw: None, touched=lambda *a, **kw: None),
        care=SimpleNamespace(hunger=0.2, act=lambda k: ""),
        sad=SimpleNamespace(relieve=lambda v: None),
        shop=SimpleNamespace(consume_treat=lambda: True),
        perms={"mochila_autonoma": True, "modo_teste": False},
        plus_prefs={"autonomy_level": "full"},
        _audio_state={"groove": 0.0},
        cognitive=None,
        self_identity=AutonomousPreferenceEngine(pet_id="palacio", seed=7),
        mischief=mischief,
        record_plus_event=lambda ev, detail="": plus_events.append((ev, detail)),
        save_plus_state=lambda: None,
        say=lambda *a, **kw: None,
    )

    ctl = InventoryController(app)
    ok, _msg = ctl.request_take("skateboard", auto=False, announce=False)
    assert ok is True
    assert widgets["skateboard"].isVisible()
    assert ctl.is_actively_playing() is True

    widgets["skateboard"].spawn_at(540.0, 700.0)
    now = time.monotonic()
    for step_i in range(40):
        t = now + step_i * 0.033
        state.playing_toy = ctl.is_actively_playing(t)
        behavior.tick(0.033, t, (640.0, 360.0), (0.0, 0.0, 1280.0, 720.0), {"roam_interval": (2.0, 5.0), "righting_after": 1.0})
        ctl.tick_frame(0.033, t, (0.0, 0.0, 1280.0, 720.0), [(0.0, 0.0, 1280.0, 720.0)])
        body.x += body.vx * 0.033
    assert body.x > 260.0

    body.grounded = True
    widgets["sketchpad"].spawn_at(body.x + 12.0, 590.0)
    inv.set_out("sketchpad", True)
    ctl.focus_toy("sketchpad", now + 2.0)
    ctl.play_focus["next_interact"] = now + 2.0
    ctl.tick_frame(0.033, now + 2.5, (0.0, 0.0, 1280.0, 720.0), [(0.0, 0.0, 1280.0, 720.0)])
    assert widgets["sketchpad"].pixel_grid in [g for _, g in SKETCHPAD_ARTS]

    ok_r, _ = ctl.request_take_random(auto=False, announce=False)
    assert ok_r is True
    ok_st, _ = ctl.request_stow_all(auto=False, announce=False)
    assert ok_st is True
    assert not any(w.isVisible() for w in widgets.values())
    assert any(ev == "toy_play" for ev, _ in plus_events)
    assert any(c for c in sound_calls)

    for w in widgets.values():
        w.close()
