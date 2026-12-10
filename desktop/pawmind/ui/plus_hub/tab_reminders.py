from __future__ import annotations

from datetime import datetime, timedelta
import time

from PySide6.QtCore import QDateTime, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.reminders import RECURRENCE_LABELS, VALID_RECURRENCES, format_due_ptbr, parse_reminder_command


class RemindersAssistantTabMixin:
    def _build_reminders_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        box_asst = QGroupBox("Modo Assistente Pessoal")
        al = QVBoxLayout(box_asst)
        row_a1 = QHBoxLayout()
        self.chk_assistant_mode = QCheckBox("Ativar Modo Assistente Pessoal (pausa travessuras automáticas e envia lembretes gentis de foco)")
        self.chk_assistant_mode.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.chk_assistant_mode.toggled.connect(self._on_assistant_mode_toggled)
        row_a1.addWidget(self.chk_assistant_mode, 1)
        al.addLayout(row_a1)

        row_a2 = QHBoxLayout()
        row_a2.addWidget(QLabel("Salvar trabalho (min):"))
        self.spn_asst_save = QSpinBox()
        self.spn_asst_save.setRange(10, 180)
        self.spn_asst_save.setValue(45)
        row_a2.addWidget(self.spn_asst_save)

        row_a2.addWidget(QLabel("Pausa / café (min):"))
        self.spn_asst_break = QSpinBox()
        self.spn_asst_break.setRange(20, 240)
        self.spn_asst_break.setValue(90)
        row_a2.addWidget(self.spn_asst_break)

        row_a2.addWidget(QLabel("Hidratação (min):"))
        self.spn_asst_hydrate = QSpinBox()
        self.spn_asst_hydrate.setRange(15, 240)
        self.spn_asst_hydrate.setValue(75)
        row_a2.addWidget(self.spn_asst_hydrate)

        btn_save_asst = QPushButton("Salvar Intervalos")
        btn_save_asst.clicked.connect(self._save_assistant_intervals)
        row_a2.addWidget(btn_save_asst)
        row_a2.addStretch(1)
        al.addLayout(row_a2)
        lay.addWidget(box_asst)

        box_quick = QGroupBox("Criar Lembrete por Frase Natural (ou pelo Chat / Microfone)")
        ql = QHBoxLayout(box_quick)
        self.txt_rem_natural = QLineEdit()
        self.txt_rem_natural.setPlaceholderText("Ex.: me lembre às 19h30 de enviar relatório | daqui a 20 minutos tomar água | todo dia 09h daily")
        self.txt_rem_natural.returnPressed.connect(self._add_reminder_natural)
        ql.addWidget(self.txt_rem_natural, 1)
        btn_nat = QPushButton("Agendar Frase")
        btn_nat.setProperty("primary", True)
        btn_nat.clicked.connect(self._add_reminder_natural)
        ql.addWidget(btn_nat)
        lay.addWidget(box_quick)

        box_new = QGroupBox("Novo Lembrete Agendado")
        nl = QVBoxLayout(box_new)
        r1 = QHBoxLayout()
        self.txt_rem_title = QLineEdit()
        self.txt_rem_title.setPlaceholderText("Título do lembrete (ex.: Reunião com a equipe, Beber água, Fazer backup...)")
        r1.addWidget(self.txt_rem_title, 2)

        self.dt_rem_due = QDateTimeEdit(QDateTime.currentDateTime().addSecs(1800))
        self.dt_rem_due.setDisplayFormat("dd/MM/yyyy HH:mm")
        self.dt_rem_due.setCalendarPopup(True)
        r1.addWidget(self.dt_rem_due, 1)
        nl.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Repetição:"))
        self.cmb_rem_rec = QComboBox()
        for key in VALID_RECURRENCES:
            self.cmb_rem_rec.addItem(RECURRENCE_LABELS[key], key)
        self.cmb_rem_rec.currentIndexChanged.connect(self._sync_rem_interval_visibility)
        r2.addWidget(self.cmb_rem_rec)

        self.lbl_rem_int = QLabel("Intervalo (min):")
        self.spn_rem_int = QSpinBox()
        self.spn_rem_int.setRange(5, 1440)
        self.spn_rem_int.setValue(60)
        r2.addWidget(self.lbl_rem_int)
        r2.addWidget(self.spn_rem_int)

        for label, delta_min in (("+15m", 15), ("+30m", 30), ("+1h", 60)):
            bp = QPushButton(label)
            bp.clicked.connect(lambda _=False, dm=delta_min: self._preset_rem_minutes(dm))
            r2.addWidget(bp)

        btn_add = QPushButton("Adicionar Lembrete")
        btn_add.setProperty("primary", True)
        btn_add.clicked.connect(self._add_reminder_form)
        r2.addWidget(btn_add)
        nl.addLayout(r2)
        lay.addWidget(box_new)

        box_list = QGroupBox("Meus Lembretes")
        ll = QVBoxLayout(box_list)
        self.lbl_rem_summary = QLabel("Nenhum lembrete agendado.")
        ll.addWidget(self.lbl_rem_summary)

        self.lst_reminders = QListWidget()
        self.lst_reminders.setMinimumHeight(175)
        ll.addWidget(self.lst_reminders, 1)

        row_act = QHBoxLayout()
        for label, fn in (
            ("Concluir ✅", self._rem_complete_selected),
            ("Adiar +10 min ⏰", self._rem_snooze_selected),
            ("Ativar / Pausar", self._rem_toggle_selected),
            ("Testar Aviso 🔔", self._rem_fire_selected),
            ("Excluir", self._rem_delete_selected),
        ):
            b = QPushButton(label)
            b.clicked.connect(fn)
            row_act.addWidget(b)
        row_act.addStretch(1)
        ll.addLayout(row_act)
        lay.addWidget(box_list, 1)

        self._sync_rem_interval_visibility()
        return w

    def _sync_rem_interval_visibility(self):
        is_int = self.cmb_rem_rec.currentData() == "interval_min"
        self.lbl_rem_int.setVisible(is_int)
        self.spn_rem_int.setVisible(is_int)

    def _preset_rem_minutes(self, mins: int):
        self.dt_rem_due.setDateTime(QDateTime.currentDateTime().addSecs(mins * 60))

    def _on_assistant_mode_toggled(self, checked: bool):
        if getattr(self, "_syncing_reminders", False):
            return
        self.app.set_assistant_mode(bool(checked))
        self.refresh_header()

    def _save_assistant_intervals(self):
        self.app.assistant_director.configure(
            save_nudge_min=self.spn_asst_save.value(),
            break_nudge_min=self.spn_asst_break.value(),
            hydrate_interval_min=self.spn_asst_hydrate.value(),
        )
        self.app.say("Intervalos do Modo Assistente atualizados!", icon="📋", duration=3.5)

    def _add_reminder_natural(self):
        raw = self.txt_rem_natural.text().strip()
        if not raw:
            return
        parsed = parse_reminder_command(raw)
        if parsed is None:
            QMessageBox.information(
                self,
                "Formato do Lembrete",
                "Inclua um horário ou prazo, por exemplo:\n"
                "• me lembre às 19h30 de enviar relatório\n"
                "• me lembre daqui a 20 minutos de beber água\n"
                "• me lembre todo dia às 09h de revisar tarefas",
            )
            return
        rem = self.app.reminders.add(
            parsed["title"],
            parsed["due_ts"],
            recurrence=parsed["recurrence"],
            interval_min=parsed["interval_min"],
        )
        self.txt_rem_natural.clear()
        self.app.say(f"Combinado! Lembrete agendado: {rem.title} ({format_due_ptbr(rem.due_ts)}).", icon="⏰", duration=5.0)
        self._refresh_reminders_tab()

    def _add_reminder_form(self):
        title = self.txt_rem_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Meus Lembretes", "Digite um título para o lembrete.")
            return
        rec = str(self.cmb_rem_rec.currentData() or "once")
        interval_min = int(self.spn_rem_int.value()) if rec == "interval_min" else 0
        due_ts = float(self.dt_rem_due.dateTime().toSecsSinceEpoch())
        if due_ts <= time.time() - 30.0:
            due_ts = (datetime.now() + timedelta(minutes=10)).timestamp()
        rem = self.app.reminders.add(title, due_ts, recurrence=rec, interval_min=interval_min)
        self.txt_rem_title.clear()
        self.dt_rem_due.setDateTime(QDateTime.currentDateTime().addSecs(1800))
        self.app.say(f"Lembrete salvo: {rem.title} ({format_due_ptbr(rem.due_ts)})!", icon="⏰", duration=4.5)
        self._refresh_reminders_tab()

    def _selected_reminder_id(self) -> str | None:
        it = self.lst_reminders.currentItem()
        if it is None:
            return None
        val = it.data(Qt.UserRole)
        return str(val) if val else None

    def _rem_complete_selected(self):
        rid = self._selected_reminder_id()
        if not rid:
            return
        self.app.complete_reminder(rid)
        self._refresh_reminders_tab()

    def _rem_snooze_selected(self):
        rid = self._selected_reminder_id()
        if not rid:
            return
        self.app.snooze_reminder(rid, 10)
        self._refresh_reminders_tab()

    def _rem_toggle_selected(self):
        rid = self._selected_reminder_id()
        if not rid:
            return
        self.app.reminders.toggle(rid)
        self._refresh_reminders_tab()

    def _rem_fire_selected(self):
        rid = self._selected_reminder_id()
        if not rid:
            return
        rem = self.app.reminders.get(rid)
        if rem is not None:
            self.app.fire_reminder_alert(rem)

    def _rem_delete_selected(self):
        rid = self._selected_reminder_id()
        if not rid:
            return
        self.app.reminders.remove(rid)
        self._refresh_reminders_tab()

    def _refresh_reminders_tab(self):
        if not hasattr(self, "lst_reminders"):
            return
        self._syncing_reminders = True
        try:
            asst = self.app.assistant_director
            self.chk_assistant_mode.setChecked(bool(asst.enabled))
            self.spn_asst_save.setValue(int(asst.save_nudge_min))
            self.spn_asst_break.setValue(int(asst.break_nudge_min))
            self.spn_asst_hydrate.setValue(int(asst.hydrate_interval_min))

            self.lst_reminders.clear()
            items = self.app.reminders.upcoming(limit=80)
            active = self.app.reminders.active_count()
            mode_txt = "ATIVO (foco protegido)" if asst.enabled else "Desligado"
            self.lbl_rem_summary.setText(
                f"Modo Assistente: {mode_txt} · {active} lembrete(s) ativo(s) · {len(items)} total"
            )
            for rem in items:
                status = "✅" if rem.completed else ("⏰" if rem.enabled else "⏸️")
                rec_lbl = RECURRENCE_LABELS.get(rem.recurrence, rem.recurrence)
                if rem.recurrence == "interval_min":
                    rec_lbl = f"A cada {rem.interval_min} min"
                due_txt = format_due_ptbr(rem.due_ts)
                line = f"{status} {rem.title}  —  {due_txt}  [{rec_lbl}]"
                it = QListWidgetItem(line)
                it.setData(Qt.UserRole, rem.id)
                self.lst_reminders.addItem(it)
        finally:
            self._syncing_reminders = False
