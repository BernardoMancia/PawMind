import json
from pathlib import Path

import android_brain as ab


def _pet_def(pet_id="palacio", seed=7):
    return json.dumps({
        "id": pet_id,
        "nome": "Palacio",
        "seed": seed,
        "temperamento": {},
    })


def test_android_v150_tick_light_has_stars_and_export_custom_name(tmp_path: Path):
    mem = tmp_path / "palacio"
    brain = ab.AndroidBrain(str(mem), _pet_def(), ram_profile="android_low")
    try:
        light = json.loads(brain.tick_light(0.1))
        assert "has_stars" in light
        assert isinstance(light["has_stars"], bool)

        full = json.loads(brain.full_snapshot_json())
        assert "has_stars" in full

        bundle = json.loads(
            ab.export_unified_v2(
                "palacio",
                str(mem),
                _pet_def(),
                "{}",
                "{}",
                "",
                "Palacio Especial",
            )
        )
        assert bundle["custom_name"] == "Palacio Especial"
        assert bundle["pet_id"] == "palacio"
    finally:
        brain.close()
