"""Source selection and the Persian request composer shared by the pages."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from local_office_ai.ui.desktop import icons
from local_office_ai.ui.desktop.components import (
    Badge,
    CallbackButton,
    Card,
    IconButton,
    PromptChips,
    RequestInput,
    SectionHeader,
    make_label,
)
from local_office_ai.ui.desktop.formatting import elide, format_file_size, ltr
from local_office_ai.ui.desktop.theme import Palette

QUICK_PROMPTS = (
    "این اطلاعات را بررسی کن، تغییرات مهم را پیدا کن و گزارش مدیریتی تهیه کن.",
    "بیشترین و کمترین ماه را با عدد مشخص کن.",
    "کیفیت داده و موارد نیازمند بررسی را تحلیل کن.",
    "دوره‌های موجود را مقایسه کن و تفاوت اصلی را توضیح بده.",
)


class FileDropZone(QFrame):
    browse_requested = Signal()
    file_dropped = Signal(str)
    files_dropped = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("CardSunken")
        self.setMinimumHeight(80)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAcceptDrops(True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)
        self.icon_label = QLabel()
        self.icon_label.setPixmap(icons.pixmap("file", "#0F766E", 30))
        texts = QVBoxLayout()
        texts.setSpacing(2)
        title = QLabel("فایل یا اسناد خود را اینجا رها کنید یا کلیک کنید")
        title.setObjectName("CardTitle")
        subtitle = QLabel("Excel، CSV، Word، PowerPoint، PDF، متن و تصویر (OCR) • فایل ورودی تغییر نمی‌کند")
        subtitle.setObjectName("Caption")
        texts.addWidget(title)
        texts.addWidget(subtitle)
        layout.addWidget(self.icon_label)
        layout.addLayout(texts, 1)

    def apply_palette(self, palette: Palette) -> None:
        self.icon_label.setPixmap(icons.pixmap("file", palette.accent, 30))

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.browse_requested.emit()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: Any) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: Any) -> None:  # noqa: N802
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if not paths:
            return
        if len(paths) == 1 and Path(paths[0]).is_dir():
            self.file_dropped.emit(paths[0])
        elif len(paths) == 1:
            self.file_dropped.emit(paths[0])
        else:
            self.files_dropped.emit(paths)
        event.acceptProposedAction()


class SourceCard(Card):
    browse_requested = Signal()
    browse_folder_requested = Signal()
    remove_requested = Signal()
    file_dropped = Signal(str)
    files_dropped = Signal(list)

    def __init__(self, palette: Palette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._palette = palette
        self.add(SectionHeader("منبع داده", "یک یا چند فایل از مسیرهای مختلف انتخاب کنید؛ فرمت‌های پشتیبانی‌شده با یک درخواست تحلیل می‌شوند."))
        self.drop_zone = FileDropZone()
        self.drop_zone.browse_requested.connect(self.browse_requested.emit)
        self.drop_zone.file_dropped.connect(self.file_dropped.emit)
        self.drop_zone.files_dropped.connect(self.files_dropped.emit)
        self.add(self.drop_zone)

        self.selected = QFrame()
        self.selected.setObjectName("CardAlt")
        selected_layout = QHBoxLayout(self.selected)
        selected_layout.setContentsMargins(14, 10, 14, 10)
        selected_layout.setSpacing(10)
        self.file_icon = QLabel()
        self.file_icon.setPixmap(icons.pixmap("file", palette.accent, 20))
        texts = QVBoxLayout()
        texts.setSpacing(1)
        self.file_name = QLabel("")
        self.file_name.setObjectName("CardTitle")
        self.file_path = QLabel("")
        self.file_path.setObjectName("Caption")
        self.file_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        texts.addWidget(self.file_name)
        texts.addWidget(self.file_path)
        self.file_badge = Badge("قابل پردازش", "success")
        self.remove_button = IconButton("trash", "حذف از فهرست")
        self.remove_button.clicked.connect(self.remove_requested.emit)
        selected_layout.addWidget(self.file_icon)
        selected_layout.addLayout(texts, 1)
        selected_layout.addWidget(self.file_badge)
        selected_layout.addWidget(self.remove_button)
        self.selected.setVisible(False)
        self.add(self.selected)

        actions = QHBoxLayout()
        self.browse_button = CallbackButton("افزودن فایل / چند فایل", self.browse_requested.emit, icon_name="file")
        self.browse_folder_button = CallbackButton("افزودن پوشه به فهرست", self.browse_folder_requested.emit, object_name="Ghost", icon_name="folder")
        actions.addWidget(self.browse_button)
        actions.addWidget(self.browse_folder_button)
        actions.addStretch(1)
        self.add_layout(actions)
        self.note = make_label(
            "می‌توانید چند فایل پراکنده انتخاب کنید و با «افزودن پوشه» فایل‌های یک پوشه و زیرپوشه‌هایش را به همان فهرست اضافه کنید.",
            "Caption",
            wrap=True,
        )
        self.add(self.note)

    def set_file(self, path: Path | None) -> None:
        self.set_files([path] if path is not None else [])

    def set_files(self, paths: list[Path]) -> None:
        items = [Path(item) for item in paths]
        if not items:
            self.selected.setVisible(False)
            return
        if len(items) == 1:
            self.file_name.setText(ltr(items[0].name))
            self.file_path.setText(elide(ltr(str(items[0])), 92))
            size_text = format_file_size(str(items[0]))
        else:
            self.file_name.setText(f"{len(items)} فایل انتخاب شده")
            shown = "، ".join(item.name for item in items[:3])
            if len(items) > 3:
                shown += f" و {len(items) - 3} فایل دیگر"
            self.file_path.setText(elide(ltr(shown), 92))
            size_text = "چند منبع"
        self.file_path.setToolTip("\n".join(str(item) for item in items))
        self.file_badge.set_status(f"قابل پردازش • {size_text}", "success")
        self.selected.setVisible(True)

    def apply_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.drop_zone.apply_palette(palette)
        self.file_icon.setPixmap(icons.pixmap("file", palette.accent, 20))
        self.remove_button.apply_palette(palette)
        self.browse_button.apply_palette(palette)
        self.browse_folder_button.apply_palette(palette)


class RequestComposer(Card):
    start_requested = Signal(str)
    stop_requested = Signal()

    def __init__(self, palette: Palette, parent: QWidget | None = None, *, compact: bool = False) -> None:
        super().__init__(parent)
        self._palette = palette
        self.compact = compact
        heading = QHBoxLayout()
        heading.setSpacing(8)
        heading.addWidget(
            SectionHeader(
                "درخواست شما",
                "به فارسی بنویسید؛ نوع تحلیل و شاخص‌های هدف از همین متن خوانده می‌شود.",
            ),
            1,
        )
        self.start_button = CallbackButton(
            "شروع تحلیل", self._emit_start, object_name="Primary", icon_name="play"
        )
        self.stop_button = CallbackButton("توقف", self.stop_requested.emit, object_name="Ghost", icon_name="stop")
        self.stop_button.setVisible(False)
        heading.addWidget(self.stop_button)
        heading.addWidget(self.start_button)
        self.add_layout(heading)

        self.input = RequestInput(
            "مثال: این اطلاعات را بررسی کن، تغییرات مهم را پیدا کن و گزارش مدیریتی تهیه کن."
        )
        self.input.setMinimumHeight(84 if compact else 96)
        self.add(self.input)
        self.chips = PromptChips(QUICK_PROMPTS)
        self.chips.chosen.connect(self._append_prompt)
        self.add(self.chips)

        self.hint = make_label("بدون درخواست، تحلیل عمومی روی ساختار فایل انجام می‌شود.", "Caption")
        self.add(self.hint)

    # ------------------------------------------------------------------ #
    def _emit_start(self) -> None:
        self.start_requested.emit(self.request_text())

    def _append_prompt(self, prompt: str) -> None:
        current = self.input.toPlainText().strip()
        self.input.setPlainText(prompt if not current else f"{current} {prompt}")
        self.input.setFocus()

    def request_text(self) -> str:
        return self.input.toPlainText().strip()

    def set_request(self, text: str) -> None:
        if text and not self.input.toPlainText().strip():
            self.input.setPlainText(text)

    def set_running(self, running: bool) -> None:
        self.start_button.setEnabled(not running)
        self.stop_button.setVisible(running)
        self.start_button.setText("در حال پردازش…" if running else "شروع تحلیل")

    def set_hint(self, text: str, tone: str = "muted") -> None:
        self.hint.setText(text)
        self.hint.setObjectName(
            {"danger": "ErrorText", "warning": "WarningText", "success": "SuccessText"}.get(tone, "Caption")
        )
        self.hint.style().unpolish(self.hint)
        self.hint.style().polish(self.hint)

    def apply_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.start_button.apply_palette(palette)
        self.stop_button.apply_palette(palette)
