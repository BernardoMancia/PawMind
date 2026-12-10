import json
import tempfile
import unittest
from pathlib import Path

import android_brain as ab


class AndroidPlusBridgeTest(unittest.TestCase):
    def test_progression_studio_chat_unified_backup_and_lan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mem = root / "memory" / "palacio"
            custom = root / "custom_pets"

            ev = json.loads(ab.progression_event(str(mem), "caress", "carinho"))
            self.assertGreater(ev["state"]["xp"], 0)
            st = json.loads(ab.progression_status(str(mem)))
            self.assertEqual(len(st["catalog"]), 48)
            self.assertEqual(len(st["state"]["daily_missions"]), 3)

            created = json.loads(ab.create_custom_pet(str(custom), json.dumps({
                "nome": "Pipoca",
                "descricao": "Pet alegre",
                "cores": {"moldura": "#ff8800", "olho": "#ffff66"},
                "acessorios": ["coroa"],
                "frases": ["Oi pipoca!"],
            })))
            self.assertEqual(created["id"], "pipoca")
            listed = json.loads(ab.list_custom_pets_api(str(custom)))
            self.assertIn("pipoca", listed)

            chat = json.loads(ab.chat_reply("{}", "palacio", "Palacio", "Oi, tudo bem?", '{"emotion":"feliz"}'))
            self.assertEqual(chat["provider"], "offline")
            self.assertTrue(len(chat["reply"]) > 5)

            palacio_def = (Path(__file__).resolve().parents[1] / "pets/palacio.json").read_text(encoding="utf-8")
            brain = ab.AndroidBrain(str(mem), palacio_def)
            brain.event("caress")
            snap = json.loads(brain.tick(0.2))
            self.assertGreaterEqual(snap["neurons"], 1200)
            self.assertGreaterEqual(snap["synapses"], 100000)
            self.assertIn("brain_stats", snap)
            self.assertIn("cognitive", snap)
            brain.save()

            jk_joke = json.loads(ab.comedy_joke_api(str(mem), "palacio"))
            self.assertTrue(len(jk_joke["texto"]) > 5)
            fb = json.loads(ab.comedy_feedback_api(str(mem), "palacio", jk_joke["estilo"], True))
            self.assertGreaterEqual(fb["iq"], 80)
            wh = json.loads(ab.comedy_wheel_api(str(mem), "palacio"))
            self.assertIn("action", wh)
            tr = json.loads(ab.teach_trick_api(str(mem), "palacio", "pirueta", "dance", "Girando!"))
            self.assertTrue(tr["ok"])
            fc = json.loads(ab.remember_fact_api(str(mem), "palacio", "apelido", "Bernardo"))
            self.assertTrue(fc["ok"])
            cs = json.loads(ab.consolidate_sleep_api(str(mem), "palacio", 49979687))
            self.assertGreaterEqual(cs["consolidations"], 1)
            jkp = json.loads(ab.jokenpo_play_api(str(mem), "palacio", "pedra"))
            self.assertIn(jkp["outcome"], ("vitoria", "derrota", "empate"))
            qn = json.loads(ab.quiz_next_api("palacio"))
            self.assertEqual(len(qn["options"]), 4)
            qa = json.loads(ab.quiz_answer_api(str(mem), "palacio", 0))
            self.assertTrue(qa["ok"])
            rf = json.loads(ab.reflex_record_api(str(mem), "palacio", 210))
            self.assertEqual(rf["xp"], 25)
            exported = ab.export_unified_v2("palacio", str(mem), palacio_def, '{"moldura":"#112233"}', '{"hydration_cups":4}', str(custom))
            parsed_bk = json.loads(exported)
            self.assertEqual(parsed_bk["format"], "pawmind")
            self.assertEqual(parsed_bk["version"], 2)
            self.assertIn("pipoca", parsed_bk["custom_pets"])

            dest = root / "restored" / "palacio"
            dest_custom = root / "restored_custom"
            applied = json.loads(ab.validate_and_apply_unified(exported, str(dest), str(dest_custom), "palacio"))
            self.assertEqual(applied["pet_id"], "palacio")
            self.assertTrue((dest / "nervous.json").is_file())
            self.assertTrue((dest_custom / "pipoca.json").is_file())

            qr = json.loads(ab.qr_matrix_json("pawmind://sync?host=127.0.0.1&port=45820&pin=123456"))
            self.assertIn(len(qr), (21, 25, 29, 33, 37, 41))
            info = json.loads(ab.start_lan_server_api("teleport", "send", exported))
            try:
                pulled = json.loads(ab.lan_pull_api(f"{info['host']}:{info['port']}", info["pin"]))
                self.assertTrue(pulled["ok"])
                self.assertEqual(pulled["bundle"]["pet_id"], "palacio")
            finally:
                ab.stop_lan_server_api()

            info2 = json.loads(ab.start_lan_server_api("sync", "sync", exported))
            try:
                synced = json.loads(ab.lan_sync_api(f"{info2['host']}:{info2['port']}", info2["pin"], exported))
                self.assertTrue(synced["ok"])
                self.assertEqual(synced["mode"], "sync")
                self.assertEqual(synced["bundle"]["pet_id"], "palacio")
            finally:
                ab.stop_lan_server_api()


if __name__ == "__main__":
    unittest.main()
