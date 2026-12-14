"""Launch the cross-platform disk scheduling simulator."""

import sys
from pathlib import Path

from matplotlib import get_data_path
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from gui.dashboard import MainWindow
from gui.styles import APP_STYLESHEET


def configure_ui_font(app: QApplication) -> None:
    """Load Matplotlib's bundled font for consistent Qt text across platforms."""
    font_path = Path(get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"
    font_id = QFontDatabase.addApplicationFont(str(font_path))
    if font_id < 0:
        raise RuntimeError(f"Unable to load the application font: {font_path}")
    families = QFontDatabase.applicationFontFamilies(font_id)
    if not families:
        raise RuntimeError(f"No font family was found in {font_path}.")
    app.setFont(QFont(families[0]))


def main() -> int:
    """Start the application event loop."""
    app = QApplication(sys.argv)
    configure_ui_font(app)
    app.setApplicationName("Disk Scheduling Studio")
    app.setOrganizationName("Disk Scheduling Lab")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
