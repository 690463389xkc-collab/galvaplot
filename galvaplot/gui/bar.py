"""Grey bars between two parts of the window that can be dragged to resize them."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget


def draw_bar(w, hot):
    """Short grey bar in the middle of `w`, blue while hovered or dragged."""
    p = QPainter(w)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    upright = w.height() > w.width()
    if hot:
        p.setBrush(QColor("#e3eaf4"))
        p.drawRoundedRect(w.rect().adjusted(1, 0, -1, 0) if upright else w.rect().adjusted(0, 1, 0, -1), 4, 4)
    p.setBrush(QColor("#2f5f9e" if hot else "#b9c1cc"))
    n = min(48, max(w.height(), w.width()) // 3)
    bw, bh = (4, n) if upright else (n, 4)
    p.drawRoundedRect((w.width() - bw) // 2, (w.height() - bh) // 2, bw, bh, 2, 2)


def free_screen(win):
    """Free screen space (left, top, right, bottom) around a window; none when it fills the screen."""
    if win.isMaximized() or win.isFullScreen():
        return 0, 0, 0, 0
    f, a = win.frameGeometry(), win.screen().availableGeometry()
    return (max(f.left() - a.left(), 0), max(f.top() - a.top(), 0),
            max(a.right() - f.right(), 0), max(a.bottom() - f.bottom(), 0))


class HeightBar(QWidget):
    """Lying bar; reports how far it was dragged up (-) or down (+) since the mouse was pressed."""
    pressed = Signal()
    dragged = Signal(int)
    released = Signal()
    reset = Signal()

    def __init__(self, tip):
        super().__init__()
        self.setFixedHeight(12)
        self.setCursor(Qt.CursorShape.SplitVCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setToolTip(tip)
        self._y = None

    def paintEvent(self, e):
        draw_bar(self, self.underMouse() or self._y is not None)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._y = e.globalPosition().toPoint().y()
            self.pressed.emit()
            self.update()

    def mouseMoveEvent(self, e):
        if self._y is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self.dragged.emit(e.globalPosition().toPoint().y() - self._y)

    def mouseReleaseEvent(self, e):
        if self._y is not None:
            self._y = None
            self.released.emit()
            self.update()

    def mouseDoubleClickEvent(self, e):
        self.reset.emit()
