import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

from pawmind import config
from pawmind.body.desenho_rosto import (
    EYE, FRAME, PADRAO, SCREEN, SHELL, SHINE, aparencia_de, draw_face,
)
from pawmind.body.pet import CX, CY, WIN
from pawmind.core.emotion import EYE_SHAPES
from pawmind.paths import Paths
from pawmind.settings_store import SettingsStore

PATHS = Paths(root=ROOT)


def pintar(aparencia, emocao="observando", blink=1.0, carinho=False):
    QApplication.instance() or QApplication([])
    img = QImage(WIN, WIN, QImage.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(CX, CY)
    draw_face(p, dict(EYE_SHAPES[emocao]), (0.0, 0.0), blink, emocao, carinho=carinho, aparencia=aparencia)
    p.end()
    return img


def pixels_de(img, cor, tolerancia=40):
    alvo = QColor(cor)
    achados = []
    for y in range(img.height()):
        for x in range(img.width()):
            c = QColor(img.pixel(x, y))
            if (abs(c.red() - alvo.red()) + abs(c.green() - alvo.green()) + abs(c.blue() - alvo.blue()) < tolerancia
                    and QColor.fromRgba(img.pixel(x, y)).alpha() > 200):
                achados.append((x, y))
    return achados


def test_bryan_continua_com_o_visual_original():
    assert "aparencia" not in config.load_pet(PATHS, "bryan")
    a = aparencia_de(config.load_pet(PATHS, "bryan").get("aparencia"))
    assert (a.moldura, a.casca, a.tela, a.olho, a.brilho) == (FRAME, SHELL, SCREEN, EYE, SHINE)
    assert a.acessorios == ()
    assert pintar(a) == pintar(PADRAO)


def test_valor_invalido_fica_com_o_padrao():
    a = aparencia_de({"moldura": "vermelho", "olho": "#12345", "tela": 7, "casca": "#AbCdEf",
                      "acessorios": {"chapeu": "#ffffff", "gravata": "azul", "oculos": "#000000"}})
    assert a.moldura == FRAME and a.olho == EYE and a.tela == SCREEN
    assert a.casca == QColor("#abcdef")
    assert [n for n, _c in a.acessorios] == ["oculos", "gravata"]
    assert dict(a.acessorios)["gravata"] == QColor("#b3261e")
    for ruim in (None, [], "x", {"acessorios": ["oculos"]}):
        assert aparencia_de(ruim).acessorios == ()


def test_palacio_desenha_toda_expressao_furry():
    a = aparencia_de(config.load_pet(PATHS, "palacio")["aparencia"])
    assert [n for n, _c in a.acessorios] == ["colar_pizza"]
    casos = [(e, 1.0, False) for e in EYE_SHAPES] + [("observando", 0.08, False), ("feliz", 1.0, True)]
    for emocao, blink, carinho in casos:
        img = pintar(a, emocao, blink, carinho)
        assert img.pixelColor(int(CX), int(CY)).alpha() > 0, emocao


def test_aparencia_chega_na_janela_do_pet(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    import shutil
    import pawmind.app as app_mod
    shutil.copytree(PATHS.pets, tmp_path / "pets")
    (tmp_path / "pets" / "sem_item.json").write_text('{"nome": "SemItem", "seed": 12345}', encoding="utf-8")
    paths = Paths(root=tmp_path)
    monkeypatch.setattr(app_mod, "PanicHotkey", lambda: SimpleNamespace(ok=True, pressed=Mock()))
    for pet, tem_acessorio in (("palacio", True), ("sem_item", False)):
        SettingsStore(paths).update(dict(config.DEFAULT_PERMISSIONS, pet=pet))
        app = app_mod.PawMindApp(SettingsStore(paths), paths)
        for timer in app.findChildren(app_mod.QTimer):
            timer.stop()
        assert bool(app.pet.aparencia.acessorios) is tem_acessorio
        app.pet.grab()


def test_fone_gamer_alinha_nas_orelhas_furry():
    QApplication.instance() or QApplication([])
    from pawmind.body.furry_face import rig_for_pet

    accent = "#ff00ff"
    for pid in ("palacio", "dokkie", "delphy", "luke"):
        rig = rig_for_pet(pid)
        ap_data = dict(config.load_pet(PATHS, pid)["aparencia"])
        ac = dict(ap_data.get("acessorios") or {})
        ac["fone_gamer"] = accent
        ap_data["acessorios"] = ac
        a = aparencia_de(ap_data)

        img = QImage(WIN, WIN, QImage.Format_ARGB32)
        img.fill(0)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(CX, CY)
        draw_face(
            p,
            dict(EYE_SHAPES["feliz"]),
            (0.0, 0.0),
            1.0,
            "feliz",
            aparencia=a,
            pet_id=pid,
            hd_art=True,
            art_dir=PATHS.assets / "art",
            now_t=0.0,
        )
        p.end()

        hits = pixels_de(img, accent, tolerancia=55)
        assert len(hits) >= 20, pid
        ys = [y - CY for _x, y in hits]
        xs = [abs(x - CX) for x, _y in hits]
        ear_y = rig["ear_y"]
        assert min(ys) < ear_y, (pid, min(ys), ear_y)
        assert max(ys) < -36.0, (pid, max(ys))
        assert max(xs) < 42.0, (pid, max(xs))
