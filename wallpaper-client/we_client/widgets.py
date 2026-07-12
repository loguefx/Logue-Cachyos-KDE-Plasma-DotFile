"""Small reusable widgets: a wrapping FlowLayout and a wallpaper card."""
from __future__ import annotations

from PySide6.QtCore import QMargins, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImageReader, QPixmap
from PySide6.QtWidgets import (
    QLabel,
    QLayout,
    QLayoutItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .library import Wallpaper


class FlowLayout(QLayout):
    """A layout that arranges children left-to-right and wraps as needed."""

    def __init__(self, parent=None, margin=0, spacing=11):
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._spacing = spacing
        self.setContentsMargins(QMargins(margin, margin, margin, margin))

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        margins = self.contentsMargins()
        effective = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x, y = effective.x(), effective.y()
        line_height = 0
        for item in self._items:
            hint = item.sizeHint()
            next_x = x + hint.width() + self._spacing
            if next_x - self._spacing > effective.right() and line_height > 0:
                x = effective.x()
                y = y + line_height + self._spacing
                next_x = x + hint.width() + self._spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y() + margins.bottom()


class WallpaperCard(QWidget):
    """A single wallpaper thumbnail with a name and selection border."""

    clicked = Signal(str)  # emits the wallpaper id

    THUMB_W = 150
    THUMB_H = 84

    def __init__(self, wp: Wallpaper, accent: str = theme.BLUE):
        super().__init__()
        self.wp = wp
        self.setObjectName("Card")
        self.setFixedWidth(self.THUMB_W)
        self.setProperty("selected", False)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.thumb = QLabel()
        self.thumb.setFixedSize(self.THUMB_W - 4, self.THUMB_H)
        self.thumb.setScaledContents(True)
        self.thumb.setAlignment(Qt.AlignCenter)
        pix = self._load_pixmap(wp, accent)
        self.thumb.setPixmap(pix)
        layout.addWidget(self.thumb)

        name = QLabel(wp.title)
        name.setObjectName("CardName")
        name.setContentsMargins(8, 6, 8, 6)
        name.setWordWrap(False)
        metrics = name.fontMetrics()
        name.setText(metrics.elidedText(wp.title, Qt.ElideRight, self.THUMB_W - 16))
        layout.addWidget(name)

    def _load_pixmap(self, wp: Wallpaper, accent: str) -> QPixmap:
        if wp.preview and wp.preview.is_file():
            reader = QImageReader(str(wp.preview))
            reader.setAutoTransform(True)
            image = reader.read()
            if not image.isNull():
                return QPixmap.fromImage(image)
        # Fallback: flat accent colour tile, like the mock's placeholder thumbs.
        pix = QPixmap(self.THUMB_W - 4, self.THUMB_H)
        pix.fill(QColor(accent))
        return pix

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        # Force style re-evaluation of the dynamic property selector.
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.wp.wid)
        super().mousePressEvent(event)
