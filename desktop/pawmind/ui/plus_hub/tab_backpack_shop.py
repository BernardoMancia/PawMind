from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory import ITEM_CATALOG, TOY_CATEGORY_LABELS
from ...core.self_identity import affinity_label
from ...core.shop import NOTEBOOK_THEMES


class BackpackShopTabMixin:
    def _build_backpack_shop_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        top = QHBoxLayout()
        self.chk_auto_backpack = QCheckBox("Mochila Autônoma (pet pega, brinca e guarda sozinho)")
        self.chk_auto_backpack.toggled.connect(self._on_toggle_auto_backpack)
        top.addWidget(self.chk_auto_backpack, 1)
        self.chk_lock_wardrobe = QCheckBox("Travar visual atual (não trocar acessórios sozinho)")
        self.chk_lock_wardrobe.toggled.connect(self._on_toggle_lock_wardrobe)
        top.addWidget(self.chk_lock_wardrobe)
        self.lbl_coins = QLabel(f"Todos os {len(ITEM_CATALOG)} brinquedos & itens 100% liberados")
        top.addWidget(self.lbl_coins)
        lay.addLayout(top)

        actions_row = QHBoxLayout()
        b_rand = QPushButton("🎲 Brinquedo Aleatório")
        b_rand.setProperty("primary", True)
        b_rand.clicked.connect(self._on_take_random_toy)
        actions_row.addWidget(b_rand)
        b_play = QPushButton("▶ Mandar Pet Brincar Agora")
        b_play.clicked.connect(self._on_play_now_toy)
        actions_row.addWidget(b_play)
        b_stow_all = QPushButton("🎒 Guardar Todos")
        b_stow_all.clicked.connect(self._on_stow_all_toys)
        actions_row.addWidget(b_stow_all)
        b_tidy = QPushButton("🧹 Recolher Bilhetes")
        b_tidy.clicked.connect(self._on_tidy_notes)
        actions_row.addWidget(b_tidy)
        lay.addLayout(actions_row)

        filter_row = QHBoxLayout()
        self.cb_toy_category = QComboBox()
        self.cb_toy_category.addItem(f"Todos ({len(ITEM_CATALOG)})", "todos")
        self.cb_toy_category.addItem("Na Tela Agora", "na_tela")
        for cat_key, cat_lbl in TOY_CATEGORY_LABELS.items():
            if cat_key == "todos":
                continue
            cnt = sum(1 for m in ITEM_CATALOG.values() if m.get("categoria") == cat_key)
            if cnt > 0:
                self.cb_toy_category.addItem(f"{cat_lbl} ({cnt})", cat_key)
        self.cb_toy_category.currentIndexChanged.connect(self._refresh_backpack_shop_tab)
        filter_row.addWidget(self.cb_toy_category)
        self.ed_toy_search = QLineEdit()
        self.ed_toy_search.setPlaceholderText("Buscar brinquedo (skate, drone, piano, pizza, bolhas, fliperama...)")
        self.ed_toy_search.textChanged.connect(self._refresh_backpack_shop_tab)
        filter_row.addWidget(self.ed_toy_search, 1)
        lay.addLayout(filter_row)

        bp_box = QGroupBox(f"Mochila & Brinquedos ({len(ITEM_CATALOG)} Itens Físicos 100% Liberados)")
        bp_outer = QVBoxLayout(bp_box)
        bp_scroll = QScrollArea()
        bp_scroll.setWidgetResizable(True)
        self._bp_container = QWidget()
        self._bp_rows_layout = QVBoxLayout(self._bp_container)
        bp_scroll.setWidget(self._bp_container)
        bp_outer.addWidget(bp_scroll)
        lay.addWidget(bp_box, 3)

        extras_box = QGroupBox("Temas do Notebook PawOS & Extras Climáticos (Todos Livres)")
        s_outer = QVBoxLayout(extras_box)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._shop_container = QWidget()
        self._shop_rows_layout = QVBoxLayout(self._shop_container)
        scroll.setWidget(self._shop_container)
        s_outer.addWidget(scroll)
        lay.addWidget(extras_box, 1)
        return w

    def _on_toggle_auto_backpack(self, checked: bool):
        if getattr(self, "_syncing_bp", False):
            return
        self.app.apply_perms({**self.app.perms, "mochila_autonoma": bool(checked)})

    def _on_toggle_lock_wardrobe(self, checked: bool):
        if getattr(self, "_syncing_bp", False):
            return
        self.app.plus_prefs["wardrobe_locked"] = bool(checked)
        self.app.save_plus_state()

    def _on_tidy_notes(self):
        self.app.inventory_ctl.request_stow("notes", auto=False, walk_first=True, announce=True)

    def _on_take_random_toy(self):
        cat = str(self.cb_toy_category.currentData() or "todos") if hasattr(self, "cb_toy_category") else "todos"
        if cat == "na_tela":
            cat = "todos"
        ok, msg = self.app.inventory_ctl.request_take_random(auto=False, category=cat, announce=True)
        if not ok:
            QMessageBox.information(self, "Mochila & Brinquedos", msg)
        self._refresh_backpack_shop_tab()
        self.refresh_header()

    def _on_play_now_toy(self):
        ok, msg = self.app.inventory_ctl.request_play_now(announce=True)
        if not ok:
            QMessageBox.information(self, "Mochila & Brinquedos", msg)
        self._refresh_backpack_shop_tab()
        self.refresh_header()

    def _on_stow_all_toys(self):
        ok, msg = self.app.inventory_ctl.request_stow_all(auto=False, announce=True)
        if not ok:
            QMessageBox.information(self, "Mochila & Brinquedos", msg)
        self._refresh_backpack_shop_tab()
        self.refresh_header()

    def _on_focus_toy(self, item_id: str):
        self.app.inventory_ctl.focus_toy(item_id, duration=20.0)
        self._refresh_backpack_shop_tab()

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
            elif item.layout() is not None:
                sub = item.layout()
                self._clear_layout(sub)
                sub.deleteLater()

    def _on_backpack_toggle(self, item_id: str, currently_out: bool):
        if currently_out:
            ok, msg = self.app.inventory_ctl.request_stow(item_id, auto=False, walk_first=True, announce=True)
        else:
            ok, msg = self.app.inventory_ctl.request_take(item_id, auto=False, announce=True)
        if not ok:
            QMessageBox.information(self, "Mochila & Brinquedos", msg)
        self._refresh_backpack_shop_tab()
        self.refresh_header()

    def _on_backpack_lock(self, item_id: str, locked: bool):
        self.app.inventory.set_locked(item_id, not locked)
        self.app.save_plus_state()
        self._refresh_backpack_shop_tab()

    def _on_apply_theme(self, theme_id: str):
        if hasattr(self.app, "apply_notebook_theme"):
            self.app.apply_notebook_theme(theme_id)
        else:
            self.app.shop.equip_notebook_theme(theme_id)
            self.app.save_plus_state()
        self._refresh_backpack_shop_tab()
        self.refresh_header()

    def _on_toggle_extra(self, extra_id: str):
        cur = self.app.shop.has_item(extra_id)
        self.app.shop.set_extra_enabled(extra_id, not cur)
        if hasattr(self.app, "apply_notebook_theme"):
            self.app.apply_notebook_theme()
        else:
            self.app.save_plus_state()
        self._refresh_backpack_shop_tab()

    def _refresh_backpack_shop_tab(self):
        self._syncing_bp = True
        try:
            self.chk_auto_backpack.setChecked(bool(self.app.perms.get("mochila_autonoma", True)))
            if hasattr(self, "chk_lock_wardrobe"):
                self.chk_lock_wardrobe.setChecked(bool(self.app.plus_prefs.get("wardrobe_locked", False)))
        finally:
            self._syncing_bp = False
        shop = self.app.shop
        catalog = self.app.inventory.catalog_status()
        out_count = sum(1 for row in catalog if row["out"])
        self.lbl_coins.setText(f"{len(catalog)} Brinquedos Livres  |  {out_count} na tela  |  Petiscos: Ilimitados")

        sel_cat = str(self.cb_toy_category.currentData() or "todos") if hasattr(self, "cb_toy_category") else "todos"
        q = self.ed_toy_search.text().strip().lower() if hasattr(self, "ed_toy_search") else ""
        ident = getattr(self.app, "self_identity", None)

        self._clear_layout(self._bp_rows_layout)
        shown = 0
        for row_data in catalog:
            iid = row_data["id"]
            out = row_data["out"]
            locked = row_data["locked"]
            cat = row_data.get("categoria", "esporte")
            if sel_cat == "na_tela" and not out:
                continue
            if sel_cat not in ("todos", "na_tela") and cat != sel_cat:
                continue
            if q and q not in row_data["nome"].lower() and q not in row_data["descricao"].lower() and q not in iid.lower():
                continue
            shown += 1
            r = QHBoxLayout()
            status_txt = "Na tela" if out else "Na mochila"
            cat_txt = TOY_CATEGORY_LABELS.get(cat, cat)
            aff_txt = ""
            if ident is not None and iid not in ("notebook", "treat"):
                sc = ident.get_affinity("toys", iid)
                if sc >= 0.28:
                    aff_txt = f" · ❤️ {affinity_label(sc)}"
            uses_txt = f" · Usos: {row_data.get('uses', 0)}" if row_data.get("uses", 0) > 0 else ""
            lbl = QLabel(
                f"{row_data['nome']}  [{cat_txt}]  —  {status_txt}"
                + (" [Travado]" if locked else "")
                + aff_txt
                + uses_txt
                + f"\n{row_data['descricao']}"
            )
            lbl.setWordWrap(True)
            r.addWidget(lbl, 1)
            if out and iid not in ("notebook", "jetpack", "treat"):
                btn_go = QPushButton("Brincar")
                btn_go.clicked.connect(lambda _=False, k=iid: self._on_focus_toy(k))
                r.addWidget(btn_go)
            btn_act = QPushButton("Guardar" if out else ("Jogar Petisco" if iid == "treat" else "Pegar"))
            btn_act.clicked.connect(lambda _=False, k=iid, o=out: self._on_backpack_toggle(k, o))
            r.addWidget(btn_act)
            btn_lk = QPushButton("Destravar" if locked else "Travar")
            btn_lk.clicked.connect(lambda _=False, k=iid, lk=locked: self._on_backpack_lock(k, lk))
            r.addWidget(btn_lk)
            self._bp_rows_layout.addLayout(r)
        if shown == 0:
            self._bp_rows_layout.addWidget(QLabel("Nenhum brinquedo encontrado com esse filtro."))
        self._bp_rows_layout.addStretch(1)

        self._clear_layout(self._shop_rows_layout)
        for tid, meta in NOTEBOOK_THEMES.items():
            r = QHBoxLayout()
            eq = shop.notebook_theme == tid
            lbl = QLabel(f"Tema Notebook: {meta['nome']}" + ("  [Ativo]" if eq else ""))
            r.addWidget(lbl, 1)
            btn = QPushButton("Ativo ✓" if eq else "Aplicar Tema")
            btn.setEnabled(not eq)
            btn.clicked.connect(lambda _=False, t=tid: self._on_apply_theme(t))
            r.addWidget(btn)
            self._shop_rows_layout.addLayout(r)

        extras_meta = (
            ("guarda_chuva", "Guarda-Chuva Climático", "Abre guarda-chuva estiloso sempre que chover."),
            ("cachecol", "Cachecol de Inverno", "Mantém o pet quentinho com cachecol animado no frio."),
            ("efeito_estelar", "Efeito Partículas Estelares", "Chuva de estrelas douradas nas vitórias e brinquedos."),
        )
        for eid, title, desc in extras_meta:
            r = QHBoxLayout()
            on = shop.has_item(eid)
            lbl = QLabel(f"{title} — {'Ativo' if on else 'Desativado'}\n{desc}")
            lbl.setWordWrap(True)
            r.addWidget(lbl, 1)
            btn = QPushButton("Desativar" if on else "Ativar")
            btn.clicked.connect(lambda _=False, k=eid: self._on_toggle_extra(k))
            r.addWidget(btn)
            self._shop_rows_layout.addLayout(r)
        self._shop_rows_layout.addStretch(1)
