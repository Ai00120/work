"""Landing page: pick a source, write the Persian request, start the analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from local_office_ai.ui.desktop.components import (
    Badge,
    CallbackButton,
    Card,
    Chip,
    MetricTile,
    SectionHeader,
    make_label,
)
from local_office_ai.ui.desktop.formatting import elide, ltr, mode_label
from local_office_ai.ui.desktop.pages.base import Page
from local_office_ai.ui.desktop.source import RequestComposer
from local_office_ai.ui.desktop.theme import Palette


class HomePage(Page):
    browse_file = Signal()
    browse_folder = Signal()
    analyze_requested = Signal(str)
    navigate = Signal(str)
    open_last = Signal()

    def __init__(self, state: Any, palette: Palette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.state = state
        self._palette = palette
        self._build()
        state.source_changed.connect(self._refresh_source)
        state.analysis_changed.connect(self._refresh_last)
        state.model_changed.connect(self._refresh_last)
        state.folder_result_changed.connect(self._refresh_last)
        self._refresh_source()
        self._refresh_last()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        hero = Card(variant="hero", margins=(26, 24, 26, 24), spacing=14, shadow=True)
        title = QLabel("دستیار هوشمند اداری")
        title.setObjectName("HeroTitle")
        subtitle = QLabel(
            "یک یا چند فایل اداری را انتخاب کنید، درخواست خود را فارسی بنویسید و گزارش مدیریتی بگیرید. "
            "همه اعداد با Python محاسبه می‌شوند و مدل محلی فقط متن را می‌نویسد."
        )
        subtitle.setObjectName("HeroSubtitle")
        subtitle.setWordWrap(True)
        hero.add(title)
        hero.add(subtitle)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        file_button = CallbackButton("انتخاب فایل / چند فایل", self.browse_file.emit, object_name="Primary", icon_name="file")
        folder_button = CallbackButton("انتخاب پوشه", self.browse_folder.emit, object_name="Ghost", icon_name="folder")
        self.source_chip = Chip("منبعی انتخاب نشده", "muted")
        actions.addWidget(file_button)
        actions.addWidget(folder_button)
        actions.addWidget(self.source_chip)
        actions.addStretch(1)
        hero.add_layout(actions)

        quick = QHBoxLayout()
        quick.setSpacing(8)
        analyze_button = CallbackButton("تحلیل فایل", lambda: self.navigate.emit("file"), object_name="Quiet", icon_name="play")
        folder_page_button = CallbackButton("تحلیل پوشه", lambda: self.navigate.emit("folder"), object_name="Quiet", icon_name="folder")
        chat_button = CallbackButton("گفت‌وگو", lambda: self.navigate.emit("chat"), object_name="Quiet", icon_name="chat")
        quick.addWidget(analyze_button)
        quick.addWidget(folder_page_button)
        quick.addWidget(chat_button)
        quick.addStretch(1)
        hero.add_layout(quick)
        self.add(hero)

        self.composer = RequestComposer(self._palette, compact=True)
        self.composer.start_requested.connect(self.analyze_requested.emit)
        self.add(self.composer)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.source_tile = MetricTile("منبع انتخاب‌شده", "—")
        self.report_tile = MetricTile("آخرین گزارش", "—")
        self.model_tile = MetricTile("تحلیل مدل", "—")
        metrics.addWidget(self.source_tile)
        metrics.addWidget(self.report_tile)
        metrics.addWidget(self.model_tile)
        self.add_layout(metrics)

        last_card = Card()
        head = QHBoxLayout()
        head.addWidget(SectionHeader("آخرین نتیجه", "خلاصه کوتاه از جدیدترین تحلیل همین نشست"), 1)
        self.open_last_button = CallbackButton("مشاهده نتیجه", self.open_last.emit, object_name="Ghost", icon_name="eye")
        self.last_chip = Badge("بدون نتیجه", "muted")
        head.addWidget(self.last_chip)
        head.addWidget(self.open_last_button)
        last_card.add_layout(head)
        self.last_summary = QLabel("هنوز تحلیلی در این نشست انجام نشده است.")
        self.last_summary.setObjectName("Muted")
        self.last_summary.setWordWrap(True)
        last_card.add(self.last_summary)
        self.last_path = QLabel("")
        self.last_path.setObjectName("Caption")
        self.last_path.setWordWrap(True)
        self.last_path.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.last_path.setAlignment(Qt.AlignmentFlag.AlignLeft)
        last_card.add(self.last_path)
        self.add(last_card)

        guide = Card()
        guide.add(SectionHeader("راهنمای سریع", "سه گام تا گزارش"))
        steps = [
            "۱. یک یا چند فایل یا پوشه انتخاب کنید؛ ساختار منابع بررسی می‌شود.",
            "۲. درخواست فارسی بنویسید یا یکی از نمونه‌ها را انتخاب کنید.",
            "۳. نتیجه را ببینید، Excel خروجی را باز کنید یا درخواست تکمیلی بدهید.",
        ]
        for step in steps:
            guide.add(make_label(step, "Muted", wrap=True))
        self.add(guide)

    # ------------------------------------------------------------------ #
    def _refresh_source(self, *_: Any) -> None:
        sources = list(getattr(self.state, "sources", []) or [])
        if len(sources) > 1:
            label = f"{len(sources)} فایل انتخاب شده"
            self.source_chip.set_status(label, "accent")
            self.source_tile.set_value(label, "تحلیل ترکیبی چندمنبعی")
            self.composer.set_hint("چند فایل انتخاب شده‌اند؛ درخواست را بنویسید و شروع کنید.", "muted")
        elif len(sources) == 1:
            self.source_chip.set_status(f"فایل: {sources[0].name}", "accent")
            self.source_tile.set_value(ltr(sources[0].name), elide(str(sources[0]), 46))
            self.composer.set_hint("منبع انتخاب شده است؛ درخواست را بنویسید و شروع کنید.", "muted")
        elif self.state.folder is not None:
            self.source_chip.set_status(f"پوشه: {self.state.folder.name}", "accent")
            self.source_tile.set_value(ltr(self.state.folder.name), elide(str(self.state.folder), 46))
            self.composer.set_hint(
                "پوشه انتخاب شده است؛ فایل‌های تیک‌خورده آن تحلیل و مقایسه می‌شوند.", "muted"
            )
        else:
            self.source_chip.set_status("منبعی انتخاب نشده", "muted")
            self.source_tile.set_value("—", "فایل یا پوشه انتخاب کنید")
            self.composer.set_hint("ابتدا یک فایل یا پوشه انتخاب کنید.", "warning")

    def _refresh_last(self, *_: Any) -> None:
        if self.state.use_ai:
            self.model_tile.set_value(self.state.model or "—", "Ollama متصل")
        else:
            self.model_tile.set_value("قواعد قطعی", "مدل محلی در دسترس نیست")
        result = self.state.last_result
        folder_result = self.state.last_folder_result
        if self.state.last_result_kind == "folder" and folder_result is not None:
            files = list(getattr(folder_result, "files", []) or [])
            self.last_summary.setText(
                f"تحلیل پوشه با {len(files)} فایل انجام شد. "
                f"{len(getattr(folder_result, 'metrics', []) or [])} شاخص مشترک پیدا شد."
            )
            path = str(getattr(folder_result, "output_path", ""))
            self.last_path.setText("خروجی: " + elide(ltr(path), 96))
            self.last_path.setToolTip(path)
            self.last_chip.set_status("آماده", "success")
            self.open_last_button.setEnabled(True)
            self.report_tile.set_value(
                Path(str(getattr(folder_result, "output_path", ""))).name or "—",
                "تحلیل پوشه",
            )
        elif result is not None:
            analysis = getattr(result, "analysis", None)
            ai = getattr(analysis, "ai", {}) if analysis is not None else {}
            response = ai.get("response") or {}
            summary = response.get("summary") or "نتیجه آماده است."
            self.last_summary.setText(elide(summary, 320))
            path = str(getattr(result, "output_path", ""))
            self.last_path.setText("خروجی: " + elide(ltr(path), 96))
            self.last_path.setToolTip(path)
            self.last_chip.set_status("آماده", "success")
            self.open_last_button.setEnabled(True)
            self.report_tile.set_value(
                Path(str(getattr(result, "output_path", ""))).name or "—",
                f"وضعیت: {getattr(result, 'status', '')}",
            )
        elif folder_result is not None:
            files = list(getattr(folder_result, "files", []) or [])
            self.last_summary.setText(
                f"تحلیل پوشه با {len(files)} فایل انجام شد. "
                f"{len(getattr(folder_result, 'metrics', []) or [])} شاخص مشترک پیدا شد."
            )
            path = str(getattr(folder_result, "output_path", ""))
            self.last_path.setText("خروجی: " + elide(ltr(path), 96))
            self.last_path.setToolTip(path)
            self.last_chip.set_status("آماده", "success")
            self.open_last_button.setEnabled(True)
            self.report_tile.set_value(
                Path(str(getattr(folder_result, "output_path", ""))).name or "—",
                "تحلیل پوشه",
            )
        else:
            self.last_summary.setText("هنوز تحلیلی در این نشست انجام نشده است.")
            self.last_path.setText("")
            self.last_chip.set_status("بدون نتیجه", "muted")
            self.open_last_button.setEnabled(False)
            self.report_tile.set_value("—", "پس از تحلیل نمایش داده می‌شود")
        self.composer.set_running(self.state.busy)

    def apply_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.composer.apply_palette(palette)
