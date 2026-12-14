"""Small reusable widgets used by the dashboard."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


def make_card(parent: QWidget | None = None, inset: bool = False) -> QFrame:
    """Create a rounded application surface with a standard layout."""
    card = QFrame(parent)
    card.setObjectName("Inset" if inset else "Card")
    card.setFrameShape(QFrame.Shape.NoFrame)
    return card


def make_heading(
    title: str, subtitle: str | None = None, parent: QWidget | None = None
) -> QWidget:
    """Create a page heading with optional supporting text."""
    container = QWidget(parent)
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    title_label = QLabel(title)
    title_label.setObjectName("PageTitle")
    layout.addWidget(title_label)
    if subtitle:
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("Muted")
        subtitle_label.setWordWrap(True)
        layout.addWidget(subtitle_label)
    return container


class MetricCard(QFrame):
    """Compact card for a single dashboard statistic."""

    def __init__(
        self,
        label: str,
        value: str = "—",
        hint: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 15, 17, 15)
        layout.setSpacing(7)
        self.label = QLabel(label.upper())
        self.label.setObjectName("Muted")
        self.label.setStyleSheet(
            "font-size: 10px; font-weight: 700; letter-spacing: 1px;"
        )
        self.value = QLabel(value)
        self.value.setObjectName("Metric")
        self.hint = QLabel(hint)
        self.hint.setObjectName("Muted")
        self.hint.setWordWrap(True)
        layout.addWidget(self.label)
        layout.addWidget(self.value)
        layout.addWidget(self.hint)

    def set_value(self, value: str, hint: str | None = None) -> None:
        self.value.setText(value)
        if hint is not None:
            self.hint.setText(hint)


def section_header(title: str, detail: str = "") -> QWidget:
    """Build a title and optional detail label for a content section."""
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    title_label = QLabel(title)
    title_label.setObjectName("SectionTitle")
    layout.addWidget(title_label)
    layout.addStretch(1)
    if detail:
        detail_label = QLabel(detail)
        detail_label.setObjectName("Muted")
        layout.addWidget(detail_label, alignment=Qt.AlignmentFlag.AlignRight)
    return container
