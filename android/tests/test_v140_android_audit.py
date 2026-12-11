import json
from pathlib import Path
from unittest.mock import patch

import android_brain as ab


def _pet_def(pet_id="palacio", seed=7):
    return json.dumps({
        "id": pet_id,
        "nome": "Palacio",
        "seed": seed,
        "temperamento": {},
    })


def test_android_downgrade_ram_profile_and_persistence(tmp_path: Path):
    mem = tmp_path / "palacio"
    brain = ab.AndroidBrain(str(mem), _pet_def(), ram_profile="android_8gb")
    try:
        assert brain.ram_profile == "android_8gb"
        assert brain.brain.brain_stats()["synapses"] >= 3_200_000
        brain.brain.stimulate({"CARESS": 0.9, "PLAY_RUSH": 0.8})
        brain.brain.step(50.0)
        brain.brain.learn(0.7, 0.1, 0.01)
        before_sum = float(abs(brain.brain.learned).sum())

        assert brain.downgrade_ram_profile() is True
        assert brain.ram_profile == "android_low"
        assert brain.brain.brain_stats()["synapses"] >= 1_100_000
        assert abs(float(abs(brain.brain.learned).sum()) - before_sum) < 1e-4
        assert brain.downgrade_ram_profile() is False

        brain.event("mischief:1")
        assert brain.mischief is True
        brain.event("mischief:1")
        assert brain.mischief is True
        brain.event("mischief:0")
        assert brain.mischief is False

        brain.save(force=True)
        assert (mem / "self_identity.json").is_file()
        assert (mem / "meme_state.json").is_file()
        assert (mem / "self_modules_index.json").is_file()
    finally:
        brain.close()


def test_android_apis_offline_no_leak_and_triggers(tmp_path: Path):
    mem = tmp_path / "luke"
    mem.mkdir(parents=True)

    res_mode = json.loads(ab.free_expression_api(str(mem), "set_mode", json.dumps({"mode": "calmo"})))
    assert res_mode["ok"] is True and res_mode["mode"] == "calmo"

    res_toggle = json.loads(ab.shop_api(str(mem), "toggle_extra", json.dumps({"item": "guarda_chuva"})))
    assert res_toggle["ok"] is True
    assert res_toggle["has_umbrella"] is False
    res_toggle2 = json.loads(ab.shop_api(str(mem), "toggle_extra", json.dumps({"item": "guarda_chuva"})))
    assert res_toggle2["has_umbrella"] is True

    with patch.object(ab, "LIFBrain", side_effect=AssertionError("Should not instantiate throwaway LIFBrain")):
        cs = json.loads(ab.cognitive_summary_api(str(mem), "luke"))
    assert cs["brain_stats"]["version"] == 7
    assert cs["brain_stats"]["pools"] == 152
    assert cs["brain_stats"]["synapses"] >= 1_100_000

    ab.teach_trick_api(str(mem), "luke", "pirueta", "dance", "Girando no ar!")
    chat_res = json.loads(ab.chat_reply("{}", "luke", "Luke", "faz pirueta", "{}", "", "[]", str(mem)))
    assert chat_res["provider"] == "trick"
    assert chat_res["triggered_action"] == "dance"

    chat_plain = json.loads(ab.chat_reply("{}", "luke", "Luke", "oi tudo bem", "{}", "", "[]", str(mem)))
    assert chat_plain["triggered_action"] == ""
