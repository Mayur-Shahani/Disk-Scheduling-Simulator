"""Application palette and Qt stylesheet."""

from string import Template


COLORS = {
    "background": "#0B0D12",
    "sidebar": "#080A0F",
    "surface": "#141821",
    "raised": "#202735",
    "accent": "#D8B56D",
    "accent_secondary": "#B7C0CE",
    "button_primary_text": "#17130A",
    "text": "#F3F0E8",
    "secondary_text": "#C2C8D2",
    "muted": "#929BAA",
    "border": "#303846",
    "input": "#10151E",
    "focus": "#E8C982",
    "accent_hover": "#E8C982",
    "accent_pressed": "#B58E49",
    "button_hover": "#293343",
    "button_pressed": "#202735",
    "disabled_background": "#191E28",
    "disabled_border": "#343B47",
    "danger": "#E17878",
    "danger_text": "#FFE4E4",
    "danger_surface": "#40272D",
    "danger_hover": "#C95D68",
    "danger_pressed": "#963E4B",
    "warning": "#E5B96D",
    "success": "#79BD98",
    "chart_completed": "#D8B56D",
    "chart_active": "#F0D28F",
    "chart_request": "#E8EAF0",
    "chart_visited": "#AEB8C7",
    "chart_current": "#FFFFFF",
    "chart_initial": "#8299B8",
    "chart_final": "#D8B56D",
    "chart_jump": "#91A9C9",
    "chart_series": "#B7C0CE",
    "chart_best": "#E8C982",
}


_STYLESHEET_TEMPLATE = Template(
    """
QWidget {
    color: $text;
    background-color: transparent;
    font-family: "DejaVu Sans";
    font-size: 13px;
}
QLabel { background-color: transparent; }
QMainWindow, QStackedWidget, QScrollArea,
QScrollArea > QWidget > QWidget {
    background-color: $background;
}
QDialog, QMessageBox { background-color: $background; color: $text; }
QMessageBox QLabel { color: $text; background: transparent; }
QFrame#Sidebar {
    background-color: $sidebar;
    border-right: 1px solid $border;
}
QFrame#Card {
    background-color: $surface;
    border: 1px solid $border;
    border-radius: 14px;
}
QFrame#Inset {
    background-color: $raised;
    border: 1px solid $border;
    border-radius: 10px;
}
QLabel#Muted { color: $muted; }
QLabel#Accent { color: $accent_secondary; }
QLabel#Metric {
    color: $text;
    font-size: 27px;
    font-weight: 700;
}
QLabel#PageTitle {
    color: $text;
    font-size: 27px;
    font-weight: 700;
}
QLabel#SectionTitle {
    color: $text;
    font-size: 16px;
    font-weight: 650;
}
QLabel#Brand { color: $text; font-size: 17px; font-weight: 700; }
QLabel#Error { color: $danger_text; }
QLabel#AlgorithmBadge {
    color: $accent_secondary;
    background-color: $raised;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 6px 10px;
    font-weight: 700;
}
QLabel#PlaybackStatus {
    color: $secondary_text;
    background-color: $raised;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 4px 8px;
}
QLabel#PlaybackStatus[state="playing"],
QLabel#PlaybackStatus[state="complete"] { color: $accent_secondary; }
QLabel#PlaybackStatus[state="paused"] { color: $warning; }
QLineEdit, QComboBox, QSpinBox {
    color: $text;
    background-color: $input;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 9px 11px;
    selection-background-color: $accent;
    selection-color: $text;
    min-height: 20px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid $focus;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {
    color: $secondary_text;
    background-color: $disabled_background;
    border-color: $disabled_border;
}
QComboBox::drop-down { border: 0; width: 28px; }
QComboBox QAbstractItemView {
    color: $text;
    background-color: $raised;
    border: 1px solid $border;
    selection-background-color: $accent;
    selection-color: $text;
}
QComboBox QAbstractItemView::item { min-height: 25px; padding: 4px 8px; }
QComboBox QAbstractItemView::item:hover { background-color: $button_hover; }
QSpinBox::up-button, QSpinBox::down-button {
    background-color: $raised;
    border-left: 1px solid $border;
    width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background-color: $button_hover;
}
QPushButton {
    color: $text;
    background-color: $raised;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: $button_hover;
    border-color: $focus;
}
QPushButton:pressed {
    background-color: $button_pressed;
    border-color: $focus;
}
QPushButton:focus { border: 2px solid $focus; }
QPushButton:disabled {
    color: $secondary_text;
    background-color: $disabled_background;
    border-color: $disabled_border;
}
QPushButton:checked {
    background-color: $button_pressed;
    color: $accent_secondary;
    border-color: $focus;
}
QPushButton#Primary {
    background-color: $accent;
    border: 1px solid $accent;
    color: $button_primary_text;
    padding: 10px 18px;
}
QPushButton#Primary:hover {
    background-color: $accent_hover;
    border-color: $accent_hover;
}
QPushButton#Primary:pressed {
    background-color: $accent_pressed;
    border-color: $focus;
}
QPushButton#Primary:focus { border: 2px solid $accent_secondary; }
QPushButton#Primary:disabled {
    color: $secondary_text;
    background-color: $disabled_background;
    border-color: $disabled_border;
}
QPushButton#Danger {
    background-color: $danger_surface;
    border-color: $danger;
}
QPushButton#Danger:hover {
    background-color: $danger_hover;
    border-color: $danger;
}
QPushButton#Danger:pressed { background-color: $danger_pressed; }
QPushButton#Danger:focus { border: 2px solid $accent_secondary; }
QPushButton#Danger:disabled {
    color: $secondary_text;
    background-color: $disabled_background;
    border-color: $disabled_border;
}
QPushButton#Nav {
    text-align: left;
    background-color: transparent;
    border: 0;
    border-radius: 8px;
    color: $secondary_text;
    padding: 11px 12px;
}
QPushButton#Nav:hover {
    background-color: $raised;
    color: $text;
}
QPushButton#Nav:checked {
    background-color: $surface;
    color: $accent_secondary;
    border-left: 3px solid $accent;
}
QTableWidget {
    color: $text;
    background-color: $surface;
    alternate-background-color: $raised;
    border: 1px solid $border;
    border-radius: 9px;
    gridline-color: $border;
    selection-background-color: $accent;
    selection-color: $text;
}
QTableWidget::item { padding: 5px; }
QHeaderView::section {
    background-color: $raised;
    color: $secondary_text;
    border: 0;
    border-bottom: 1px solid $border;
    padding: 9px;
    font-weight: 600;
}
QTableCornerButton::section { background-color: $raised; border: 0; }
QMenu {
    color: $text;
    background-color: $raised;
    border: 1px solid $border;
}
QMenu::item { padding: 6px 24px; }
QMenu::item:selected { background-color: $accent; color: $text; }
QScrollBar:vertical {
    background: $background;
    width: 10px;
    margin: 0;
}
QScrollBar:horizontal {
    background: $background;
    height: 10px;
    margin: 0;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: $raised;
    min-height: 24px;
    min-width: 24px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: $focus;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
QToolTip {
    color: $text;
    background-color: $raised;
    border: 1px solid $border;
    padding: 5px 7px;
}

"""
)

APP_STYLESHEET = _STYLESHEET_TEMPLATE.substitute(COLORS)













