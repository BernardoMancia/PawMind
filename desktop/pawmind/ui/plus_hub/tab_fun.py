from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...core.character_play import PLAY_CATEGORIES, PLAY_CATEGORY_LABELS
from ...core.meme_engine import MEME_TEMPLATES, STICKER_CATALOG


class FunComedyTabMixin:
    def _build_fun_comedy_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)

        g_com = QGroupBox("Motor de Comédia & Shows ao Vivo")
        cl = QVBoxLayout(g_com)
        self.lbl_comedy_out = QLabel("Toque em Piada, Horóscopo, Conselho ou Roleta da Zueira!")
        self.lbl_comedy_out.setWordWrap(True)
        cl.addWidget(self.lbl_comedy_out)
        r1 = QHBoxLayout()
        for label, fn in [
            ("Piada do Pet", self._on_joke),
            ("👍 Ri muito!", lambda: self._on_joke_vote(True)),
            ("👎 Sem graça", lambda: self._on_joke_vote(False)),
            ("Horóscopo Furado", self._on_horoscope),
            ("Conselho Absurdo", self._on_advice),
        ]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            r1.addWidget(b)
        cl.addLayout(r1)
        r2 = QHBoxLayout()
        btn_wheel = QPushButton("Girar Roleta da Zueira")
        btn_wheel.setProperty("primary", True)
        btn_wheel.clicked.connect(self._on_roulette)
        r2.addWidget(btn_wheel)
        for label, fn in [
            ("Show de Dança", self.app.trigger_dance),
            ("Modo Ninja", self.app.trigger_ninja),
            ("Drama de Novela", self.app.trigger_drama),
            ("Perseguir Cursor", self.app.trigger_cursor_chase),
        ]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            r2.addWidget(b)
        cl.addLayout(r2)
        lay.addWidget(g_com)

        g_free = QGroupBox("Memes Personalizados (200+), Imagens (100+) & Brincadeiras (100+)")
        frl = QVBoxLayout(g_free)
        self.lbl_fun_stats = QLabel("Carregando acervo personalizado...")
        self.lbl_fun_stats.setWordWrap(True)
        frl.addWidget(self.lbl_fun_stats)
        self.lbl_free_expr = QLabel("Cada personagem tem 200+ memes, 100 imagens exclusivas, 100+ brincadeiras e cria novos na hora!")
        self.lbl_free_expr.setWordWrap(True)
        frl.addWidget(self.lbl_free_expr)

        r_fr1 = QHBoxLayout()
        b_meme = QPushButton("Mandar Meme 🎨")
        b_meme.setProperty("primary", True)
        b_meme.clicked.connect(self._on_send_meme_now)
        b_inv_meme = QPushButton("Inventar Novo Meme ✨")
        b_inv_meme.clicked.connect(self._on_invent_meme_now)
        b_mk_meme = QPushButton("Criar Meu Meme 🛠️")
        b_mk_meme.clicked.connect(self._on_create_custom_meme_dialog)
        b_art = QPushButton("Desenhar Arte 🖌️")
        b_art.clicked.connect(self._on_draw_art_now)
        r_fr1.addWidget(b_meme)
        r_fr1.addWidget(b_inv_meme)
        r_fr1.addWidget(b_mk_meme)
        r_fr1.addWidget(b_art)
        frl.addLayout(r_fr1)

        r_fr2 = QHBoxLayout()
        b_img = QPushButton("Brincar com Imagem 🖼️")
        b_img.setProperty("primary", True)
        b_img.clicked.connect(self._on_play_image_now)
        b_play = QPushButton("Nova Brincadeira 🎲")
        b_play.clicked.connect(self._on_start_character_play)
        b_inv_play = QPushButton("Inventar Brincadeira ✨")
        b_inv_play.clicked.connect(self._on_invent_play_now)
        b_mk_play = QPushButton("Criar Brincadeira ➕")
        b_mk_play.clicked.connect(self._on_create_custom_play_dialog)
        r_fr2.addWidget(b_img)
        r_fr2.addWidget(b_play)
        r_fr2.addWidget(b_inv_play)
        r_fr2.addWidget(b_mk_play)
        frl.addLayout(r_fr2)

        r_fr3 = QHBoxLayout()
        b_desk_meme = QPushButton("Trazer Meme na Tela 🖼️")
        b_desk_meme.clicked.connect(lambda: self.app.bring_desktop_meme(force=True))
        b_postit = QPushButton("Colar Post-it 📌")
        b_postit.clicked.connect(lambda: self.app.paste_desktop_postit(force=True))
        b_sign = QPushButton("Erguer Placa 🪧")
        b_sign.clicked.connect(lambda: self.app.raise_fun_sign())
        b_web = QPushButton("Buscar Curiosidade 🌐")
        b_web.clicked.connect(lambda: self.app.trigger_browser_curiosity(force=True))
        r_fr3.addWidget(b_desk_meme)
        r_fr3.addWidget(b_postit)
        r_fr3.addWidget(b_sign)
        r_fr3.addWidget(b_web)
        frl.addLayout(r_fr3)

        r_fr4 = QHBoxLayout()
        b_surp = QPushButton("Surpreenda-me (Ação Livre!) ✨")
        b_surp.clicked.connect(self._on_surprise_free_action)
        b_gal = QPushButton("Pasta Extra de Memes/GIFs 📁")
        b_gal.clicked.connect(self._on_pick_meme_gallery)
        r_fr4.addWidget(b_surp)
        r_fr4.addWidget(b_gal)
        frl.addLayout(r_fr4)
        lay.addWidget(g_free)

        g_games = QGroupBox("Mini-Games Rápidos & Transparentes")
        gl = QVBoxLayout(g_games)
        r_bug = QHBoxLayout()
        b_bug = QPushButton("Jogar Caça-Bugs Transparente na Tela")
        b_bug.setProperty("primary", True)
        b_bug.clicked.connect(self.app.open_bughunt)
        r_bug.addWidget(b_bug)
        b_sling = QPushButton("Jogar Estilingue Transparente HD")
        b_sling.clicked.connect(self.app.open_slingshot)
        r_bug.addWidget(b_sling)
        gl.addLayout(r_bug)

        self.lbl_jokenpo = QLabel("Jokenpô Trapaceiro: escolha sua jogada! (Fique de olho se o pet tentar roubar!)")
        self.lbl_jokenpo.setWordWrap(True)
        gl.addWidget(self.lbl_jokenpo)
        r_jk = QHBoxLayout()
        for mv in ("pedra", "papel", "tesoura"):
            b = QPushButton(mv.capitalize())
            b.clicked.connect(lambda _=False, m=mv: self._play_jokenpo(m))
            r_jk.addWidget(b)
        b_catch = QPushButton("Peguei no flagra!")
        b_catch.clicked.connect(self._catch_jokenpo_cheat)
        r_jk.addWidget(b_catch)
        gl.addLayout(r_jk)

        self.lbl_quiz = QLabel("Quiz & Reflexo: clique em 'Nova Pergunta' ou teste seu reflexo!")
        self.lbl_quiz.setWordWrap(True)
        gl.addWidget(self.lbl_quiz)
        r_qz_top = QHBoxLayout()
        b_qnext = QPushButton("Nova Pergunta do Quiz")
        b_qnext.clicked.connect(self._quiz_next)
        r_qz_top.addWidget(b_qnext)
        self.btn_reflex = QPushButton("Iniciar Desafio de Reflexo")
        self.btn_reflex.clicked.connect(self._reflex_click)
        r_qz_top.addWidget(self.btn_reflex)
        gl.addLayout(r_qz_top)
        self._quiz_btns: list[QPushButton] = []
        r_qopts = QHBoxLayout()
        for idx in range(4):
            b = QPushButton(f"Opção {idx + 1}")
            b.setEnabled(False)
            b.clicked.connect(lambda _=False, i=idx: self._quiz_answer(i))
            self._quiz_btns.append(b)
            r_qopts.addWidget(b)
        gl.addLayout(r_qopts)
        lay.addWidget(g_games)

        g_mis = QGroupBox("Missões Diárias Divertidas")
        ml = QVBoxLayout(g_mis)
        self.list_missions = QListWidget()
        self.list_missions.setMaximumHeight(110)
        ml.addWidget(self.list_missions)
        lay.addWidget(g_mis)

        self._reflex_armed = False
        self._reflex_timer = QTimer(self)
        self._reflex_timer.setSingleShot(True)
        self._reflex_timer.timeout.connect(self._reflex_ready)
        scroll.setWidget(w)
        return scroll

    def _refresh_fun_tab(self):
        if hasattr(self, "lbl_fun_stats") and hasattr(self.app, "meme_engine"):
            st = self.app.meme_engine.summary_stats()
            self.lbl_fun_stats.setText(
                f"Acervo de {self.app.nome}: {st['total_memes']} memes "
                f"({st['base_memes']} nativos + {st['custom_memes']} criados) · "
                f"{st['images']} imagens · {st['total_plays']} brincadeiras "
                f"({st['base_plays']} nativas + {st['custom_plays']} criadas)"
            )
        prog = self.app.progression
        if hasattr(self, "list_missions"):
            self.list_missions.clear()
            for m in prog.ensure_daily_missions():
                st = "✓" if m["done"] else f"{m['progress']}/{m['target']}"
                self.list_missions.addItem(f"[{st}] {m['titulo']} (+{m['xp']} XP) — {m['descricao']}")

    def _on_joke(self):
        res = self.app.trigger_joke()
        self.lbl_comedy_out.setText(f"[{res['estilo']}] {res['texto']}")
        self.refresh_header()
        self._refresh_fun_tab()

    def _on_joke_vote(self, liked: bool):
        self.app.give_joke_feedback(liked)
        self.lbl_comedy_out.setText(
            "Feedback registrado! Sinapses e Bandit UCB1 atualizados para o seu estilo de humor."
        )
        self.refresh_header()

    def _on_horoscope(self):
        self.lbl_comedy_out.setText(self.app.get_horoscope_text())

    def _on_advice(self):
        self.lbl_comedy_out.setText(self.app.get_advice_text())

    def _on_roulette(self):
        res = self.app.trigger_roulette()
        self.lbl_comedy_out.setText(f"ROLETA: {res['title']} — {res['message']}")
        self.refresh_header()
        self._refresh_fun_tab()

    def _play_jokenpo(self, move: str):
        res = self.app.jokenpo.play(move)
        self.app.record_plus_event("jokenpo", detail=f"Jokenpô ({res['outcome']})")
        self.app.cognitive.observe_interaction("jokenpo", reward=0.6 if res["outcome"] == "vitoria" else 0.2)
        if res["cheated"]:
            self.app.sound.play("cheat")
        elif res["outcome"] == "vitoria":
            self.app.sound.play("win")
        else:
            self.app.sound.play("poke")
        sc = res["score"]
        self.lbl_jokenpo.setText(
            f"Você: {res['player']} × Pet: {res['pet']} → {res['message']} "
            f"(Placar: {sc['wins']}V / {sc['losses']}D / {sc['draws']}E)"
        )
        self.refresh_header()
        self._refresh_fun_tab()

    def _catch_jokenpo_cheat(self):
        res = self.app.jokenpo.catch_cheat()
        if res["ok"]:
            self.app.record_plus_event("cheat_caught", detail="Pegou trapaça no Jokenpô")
            self.app.sound.play("achievement")
        self.lbl_jokenpo.setText(res["message"])
        self.refresh_header()
        self._refresh_fun_tab()

    def _quiz_next(self):
        q = self.app.quiz.next_question()
        self.lbl_quiz.setText(f"[{q['tag'].upper()}] {q['question']}")
        for idx, opt in enumerate(q["options"][:4]):
            self._quiz_btns[idx].setText(opt)
            self._quiz_btns[idx].setEnabled(True)

    def _quiz_answer(self, idx: int):
        res = self.app.quiz.answer(idx)
        for b in self._quiz_btns:
            b.setEnabled(False)
        if res.get("correct"):
            self.app.record_plus_event("quiz_ok", detail="Acertou Quiz")
            self.app.cognitive.observe_interaction("quiz", reward=0.8)
            self.app.sound.play("quiz_ok")
        self.lbl_quiz.setText(res["message"])
        self.refresh_header()
        self._refresh_fun_tab()

    def _reflex_click(self):
        if not self._reflex_armed:
            wait = self.app.quiz.arm_reflex()
            self._reflex_armed = True
            self.btn_reflex.setText("AGUARDE...")
            self.lbl_quiz.setText("Espere o botão ficar PRONTO e clique o mais rápido possível!")
            self._reflex_timer.start(int(wait * 1000))
        else:
            self._reflex_timer.stop()
            res = self.app.quiz.tap_reflex()
            self._reflex_armed = False
            self.btn_reflex.setText("Iniciar Desafio de Reflexo")
            if res.get("ok"):
                self.app.record_plus_event("reflex_ok", detail=f"Reflexo {res['ms']}ms")
                self.app.sound.play("quiz_ok")
            self.lbl_quiz.setText(res["message"])
            self.refresh_header()
            self._refresh_fun_tab()

    def _reflex_ready(self):
        if self._reflex_armed:
            self.btn_reflex.setText("CLIQUE AGORA! (VERDE)")

    def _on_surprise_free_action(self):
        self.app.trigger_free_expression_now(user_request="Faça algo totalmente livre, inesperado e criativo agora!")
        self.lbl_free_expr.setText("Córtex Híbrido criando uma ação 100% livre na hora...")

    def _on_send_meme_now(self):
        spec = self.app.send_character_meme()
        self.lbl_free_expr.setText(f"Meme enviado: {spec.get('title', 'Meme')} ({spec.get('template', '')})")
        self._refresh_fun_tab()

    def _on_invent_meme_now(self):
        spec = self.app.invent_new_meme_now()
        self.lbl_free_expr.setText(f"Novo meme inventado e salvo: {spec.get('title', 'Meme')}!")
        self._refresh_fun_tab()

    def _on_create_custom_meme_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Criar Novo Meme para {self.app.nome}")
        form = QFormLayout(dlg)
        ed_title = QLineEdit()
        ed_title.setPlaceholderText(f"Ex.: Plantão de {self.app.nome}")
        ed_top = QLineEdit()
        ed_top.setPlaceholderText("Texto de cima do meme (obrigatório)")
        ed_bottom = QLineEdit()
        ed_bottom.setPlaceholderText("Texto de baixo / punchline")
        cb_tpl = QComboBox()
        for t in MEME_TEMPLATES[:8]:
            cb_tpl.addItem(t, t)
        cb_st = QComboBox()
        for k, v in STICKER_CATALOG.items():
            cb_st.addItem(f"{v['emoji']} {v['label']}", k)
        ed_img = QLineEdit()
        ed_img.setPlaceholderText("Opcional: caminho de imagem PNG/JPG/WEBP/GIF")
        b_pick = QPushButton("Escolher Imagem...")

        def _pick_img():
            f, _ = QFileDialog.getOpenFileName(dlg, "Escolher Imagem", "", "Imagens (*.png *.jpg *.jpeg *.webp *.gif)")
            if f:
                ed_img.setText(f)

        b_pick.clicked.connect(_pick_img)
        img_row = QHBoxLayout()
        img_row.addWidget(ed_img, 1)
        img_row.addWidget(b_pick)
        form.addRow("Título:", ed_title)
        form.addRow("Texto Superior:", ed_top)
        form.addRow("Texto Inferior:", ed_bottom)
        form.addRow("Modelo:", cb_tpl)
        form.addRow("Figurinha:", cb_st)
        form.addRow("Imagem (opcional):", img_row)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        form.addRow(bb)
        if dlg.exec() == QDialog.Accepted:
            top = ed_top.text().strip()
            img_p = ed_img.text().strip()
            if not top and not img_p:
                return
            tpl = "local_image" if img_p else str(cb_tpl.currentData() or "classic_meme")
            spec = self.app.create_custom_meme_now(
                title=ed_title.text().strip(),
                top=top or "Olha esse meme novo!",
                bottom=ed_bottom.text().strip(),
                template=tpl,
                sticker=str(cb_st.currentData() or "sparkle"),
                image_path=img_p,
            )
            self.lbl_free_expr.setText(f"Meme criado e salvo: {spec.get('title', 'Meme')}!")
            self._refresh_fun_tab()

    def _on_play_image_now(self):
        res = self.app.play_with_character_image()
        if res is not None:
            self.lbl_free_expr.setText(f"Brincadeira visual aberta com uma das imagens de {self.app.nome}!")
        else:
            self.lbl_free_expr.setText("Nenhuma imagem encontrada na galeria ainda.")

    def _on_start_character_play(self):
        card = self.app.start_character_play()
        if card is not None:
            self.lbl_free_expr.setText(f"Brincadeira ativa: {card.get('title', 'Brincadeira')}")

    def _on_invent_play_now(self):
        card = self.app.invent_new_play_now()
        if card is not None:
            self.lbl_free_expr.setText(f"Nova brincadeira inventada e salva: {card.get('title', 'Brincadeira')}!")
        self._refresh_fun_tab()

    def _on_create_custom_play_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Criar Nova Brincadeira para {self.app.nome}")
        form = QFormLayout(dlg)
        ed_title = QLineEdit()
        ed_title.setPlaceholderText("Ex.: Desafio Relâmpago")
        cb_cat = QComboBox()
        for c in PLAY_CATEGORIES:
            cb_cat.addItem(PLAY_CATEGORY_LABELS.get(c, c), c)
        ed_q = QLineEdit()
        ed_q.setPlaceholderText("Pergunta ou desafio da brincadeira")
        ed_o1 = QLineEdit()
        ed_o1.setPlaceholderText("Opção 1 (obrigatória)")
        ed_o2 = QLineEdit()
        ed_o2.setPlaceholderText("Opção 2 (obrigatória)")
        ed_o3 = QLineEdit()
        ed_o3.setPlaceholderText("Opção 3 (opcional)")
        form.addRow("Título:", ed_title)
        form.addRow("Categoria:", cb_cat)
        form.addRow("Pergunta:", ed_q)
        form.addRow("Opção 1:", ed_o1)
        form.addRow("Opção 2:", ed_o2)
        form.addRow("Opção 3:", ed_o3)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        form.addRow(bb)
        if dlg.exec() == QDialog.Accepted:
            opts = [x.text().strip() for x in (ed_o1, ed_o2, ed_o3) if x.text().strip()]
            q = ed_q.text().strip()
            if q and len(opts) >= 2:
                card = self.app.create_custom_play_now(
                    ed_title.text().strip() or "Brincadeira Nova",
                    q,
                    opts,
                    category=str(cb_cat.currentData() or "play_challenge"),
                )
                if card is not None:
                    self.lbl_free_expr.setText(f"Brincadeira criada e salva: {card.get('title', '')}!")
                    self._refresh_fun_tab()

    def _on_draw_art_now(self):
        spec = self.app.send_character_meme(template="pixel_art_canvas")
        self.lbl_free_expr.setText(f"Desenho ao vivo exibido: {spec.get('title', 'Arte')}")

    def _on_pick_meme_gallery(self):
        folder = QFileDialog.getExistingDirectory(self, "Escolher Pasta de Memes / GIFs / Imagens")
        if folder:
            self.app.meme_engine.set_gallery_folder(folder)
            self.app.plus_prefs["meme_folder"] = folder
            self.app.plus_prefs["meme_gallery_folder"] = folder
            self.app.save_plus_state()
            self.lbl_free_expr.setText(f"Galeria de memes configurada: {folder}")
            self._refresh_fun_tab()
