"""
Иконки UI-кита.

Рисуются кодом в единой сетке 24×24: не нужны PNG-ассеты и отдельные
цветовые варианты, иконка всегда получает нужный цвет интерфейса.
"""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QApplication


def _pen(painter: QPainter, color: str, width: float = 1.8) -> None:
    pen = QPen(QColor(color))
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)


def draw_icon(painter: QPainter, name: str, color: str, size: float = 24) -> None:
    """Рисует иконку name в квадрате size×size с левым верхним углом (0, 0)."""
    painter.save()
    painter.scale(size / 24.0, size / 24.0)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    _pen(painter, color)

    if name == "search":
        painter.drawEllipse(QRectF(4, 4, 12.5, 12.5))
        painter.drawLine(QPointF(15, 15), QPointF(21, 21))
    elif name == "plus":
        painter.drawLine(QPointF(12, 4), QPointF(12, 20))
        painter.drawLine(QPointF(4, 12), QPointF(20, 12))
    elif name == "minus":
        painter.drawLine(QPointF(4, 12), QPointF(20, 12))
    elif name == "pencil":
        path = QPainterPath()
        path.moveTo(4, 20)
        path.lineTo(5.5, 14.5)
        path.lineTo(16, 4)
        path.lineTo(20, 8)
        path.lineTo(9.5, 18.5)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(13.5, 6.5), QPointF(17.5, 10.5))
    elif name == "trash":
        painter.drawLine(QPointF(4, 7), QPointF(20, 7))
        painter.drawLine(QPointF(9, 7), QPointF(9, 4))
        painter.drawLine(QPointF(9, 4), QPointF(15, 4))
        painter.drawLine(QPointF(15, 4), QPointF(15, 7))
        path = QPainterPath()
        path.moveTo(6, 7)
        path.lineTo(7, 21)
        path.lineTo(17, 21)
        path.lineTo(18, 7)
        painter.drawPath(path)
        painter.drawLine(QPointF(10, 11), QPointF(10, 17))
        painter.drawLine(QPointF(14, 11), QPointF(14, 17))
    elif name == "key":
        painter.drawEllipse(QRectF(3.5, 8, 8, 8))
        painter.drawLine(QPointF(11.5, 12), QPointF(21, 12))
        painter.drawLine(QPointF(17, 12), QPointF(17, 16))
        painter.drawLine(QPointF(20, 12), QPointF(20, 15))
    elif name == "logout":
        painter.drawLine(QPointF(13, 4), QPointF(5, 4))
        painter.drawLine(QPointF(5, 4), QPointF(5, 20))
        painter.drawLine(QPointF(5, 20), QPointF(13, 20))
        painter.drawLine(QPointF(11, 12), QPointF(21, 12))
        painter.drawLine(QPointF(17, 8), QPointF(21, 12))
        painter.drawLine(QPointF(21, 12), QPointF(17, 16))
    elif name == "user":
        painter.drawEllipse(QRectF(8, 3.5, 8, 8))
        path = QPainterPath()
        path.moveTo(4, 21)
        path.cubicTo(4, 15.5, 8, 13.5, 12, 13.5)
        path.cubicTo(16, 13.5, 20, 15.5, 20, 21)
        painter.drawPath(path)
    elif name == "users":
        painter.drawEllipse(QRectF(8.5, 4, 6.5, 6.5))
        path = QPainterPath()
        path.moveTo(5, 20)
        path.cubicTo(5, 15.5, 8, 13.5, 11.7, 13.5)
        path.cubicTo(15.5, 13.5, 18.5, 15.5, 18.5, 20)
        painter.drawPath(path)
        painter.drawArc(QRectF(2, 8, 6, 6), 90 * 16, 150 * 16)
        painter.drawArc(QRectF(16, 8, 6, 6), -60 * 16, 150 * 16)
    elif name == "box":
        path = QPainterPath()
        path.moveTo(12, 3)
        path.lineTo(20.5, 7.5)
        path.lineTo(20.5, 16.5)
        path.lineTo(12, 21)
        path.lineTo(3.5, 16.5)
        path.lineTo(3.5, 7.5)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(3.5, 7.5), QPointF(12, 12))
        painter.drawLine(QPointF(20.5, 7.5), QPointF(12, 12))
        painter.drawLine(QPointF(12, 12), QPointF(12, 21))
    elif name == "cart":
        painter.drawLine(QPointF(3, 4), QPointF(5.5, 4))
        painter.drawLine(QPointF(5.5, 4), QPointF(8, 15))
        painter.drawLine(QPointF(8, 15), QPointF(19, 15))
        painter.drawLine(QPointF(9, 7), QPointF(21, 7))
        painter.drawLine(QPointF(21, 7), QPointF(19, 15))
        painter.drawEllipse(QRectF(8, 18, 2.6, 2.6))
        painter.drawEllipse(QRectF(16.5, 18, 2.6, 2.6))
    elif name == "chart":
        painter.drawLine(QPointF(3, 20), QPointF(21, 20))
        painter.drawLine(QPointF(3, 20), QPointF(3, 4))
        painter.drawLine(QPointF(6.5, 16), QPointF(6.5, 12))
        painter.drawLine(QPointF(11.5, 16), QPointF(11.5, 7))
        painter.drawLine(QPointF(16.5, 16), QPointF(16.5, 10))
        painter.drawLine(QPointF(21, 16), QPointF(21, 4.5))
    elif name == "wallet":
        path = QPainterPath()
        path.addRoundedRect(QRectF(3, 6, 18, 14), 1.5, 1.5)
        painter.drawPath(path)
        painter.drawLine(QPointF(3, 10), QPointF(21, 10))
        painter.drawLine(QPointF(16, 5), QPointF(18, 6))
        painter.drawEllipse(QRectF(15.5, 12.5, 2, 2))
    elif name == "refresh":
        painter.drawArc(QRectF(4, 4, 16, 16), 30 * 16, 280 * 16)
        painter.drawLine(QPointF(18.5, 3.5), QPointF(19.5, 8))
        painter.drawLine(QPointF(19.5, 8), QPointF(15, 8.5))
    elif name == "close":
        painter.drawLine(QPointF(5, 5), QPointF(19, 19))
        painter.drawLine(QPointF(19, 5), QPointF(5, 19))
    elif name == "minimize":
        painter.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif name == "check":
        painter.drawLine(QPointF(4, 12.5), QPointF(9.5, 18))
        painter.drawLine(QPointF(9.5, 18), QPointF(20, 6))
    elif name == "alert":
        path = QPainterPath()
        path.moveTo(12, 3)
        path.lineTo(22, 20)
        path.lineTo(2, 20)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(12, 9), QPointF(12, 14))
        painter.drawPoint(QPointF(12, 17))
    elif name == "info":
        painter.drawEllipse(QRectF(3, 3, 18, 18))
        painter.drawLine(QPointF(12, 10.5), QPointF(12, 17))
        painter.drawPoint(QPointF(12, 7.5))
    elif name == "chevron-down":
        painter.drawLine(QPointF(5, 9), QPointF(12, 16))
        painter.drawLine(QPointF(12, 16), QPointF(19, 9))
    elif name == "chevron-up":
        painter.drawLine(QPointF(5, 15), QPointF(12, 8))
        painter.drawLine(QPointF(12, 8), QPointF(19, 15))
    elif name == "chevron-left":
        painter.drawLine(QPointF(15, 5), QPointF(8, 12))
        painter.drawLine(QPointF(8, 12), QPointF(15, 19))
    elif name == "chevron-right":
        painter.drawLine(QPointF(9, 5), QPointF(16, 12))
        painter.drawLine(QPointF(16, 12), QPointF(9, 19))
    elif name == "arrow-right":
        painter.drawLine(QPointF(3, 12), QPointF(21, 12))
        painter.drawLine(QPointF(15, 6), QPointF(21, 12))
        painter.drawLine(QPointF(21, 12), QPointF(15, 18))
    elif name == "dots":
        painter.setBrush(QColor(color))
        painter.setPen(Qt.PenStyle.NoPen)
        for x in (6, 12, 18):
            painter.drawEllipse(QPointF(x, 12), 1.7, 1.7)
    elif name == "eye":
        path = QPainterPath()
        path.moveTo(2.5, 12)
        path.cubicTo(6, 6, 18, 6, 21.5, 12)
        path.cubicTo(18, 18, 6, 18, 2.5, 12)
        painter.drawPath(path)
        painter.drawEllipse(QRectF(9, 9, 6, 6))
    elif name == "eye-off":
        path = QPainterPath()
        path.moveTo(2.5, 12)
        path.cubicTo(6, 6, 18, 6, 21.5, 12)
        path.cubicTo(18, 18, 6, 18, 2.5, 12)
        painter.drawPath(path)
        painter.drawEllipse(QRectF(9, 9, 6, 6))
        painter.drawLine(QPointF(4, 4), QPointF(20, 20))
    elif name == "shield":
        path = QPainterPath()
        path.moveTo(12, 2.5)
        path.lineTo(20, 6)
        path.lineTo(20, 12)
        path.cubicTo(20, 17, 16.5, 20, 12, 21.5)
        path.cubicTo(7.5, 20, 4, 17, 4, 12)
        path.lineTo(4, 6)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(8.5, 12), QPointF(11, 14.5))
        painter.drawLine(QPointF(11, 14.5), QPointF(16, 9))
    elif name == "receipt":
        path = QPainterPath()
        path.moveTo(5, 3)
        path.lineTo(19, 3)
        path.lineTo(19, 21)
        path.lineTo(16.5, 19)
        path.lineTo(14, 21)
        path.lineTo(12, 19)
        path.lineTo(10, 21)
        path.lineTo(7.5, 19)
        path.lineTo(5, 21)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(8, 8), QPointF(16, 8))
        painter.drawLine(QPointF(8, 12), QPointF(16, 12))
        painter.drawLine(QPointF(8, 16), QPointF(13, 16))
    elif name == "filter":
        painter.drawLine(QPointF(3, 5), QPointF(21, 5))
        painter.drawLine(QPointF(6, 12), QPointF(18, 12))
        painter.drawLine(QPointF(9.5, 19), QPointF(14.5, 19))
    elif name == "settings":
        painter.drawEllipse(QRectF(8, 8, 8, 8))
        painter.drawEllipse(QRectF(10.5, 10.5, 3, 3))
        for angle in range(0, 360, 45):
            painter.save()
            painter.translate(12, 12)
            painter.rotate(angle)
            painter.drawLine(QPointF(0, -9.5), QPointF(0, -6))
            painter.restore()
    else:
        painter.drawEllipse(QRectF(4, 4, 16, 16))

    painter.restore()


def make_icon(name: str, color: str, size: int = 20) -> QIcon:
    """Создаёт QIcon с учётом масштаба экрана."""
    screen = QApplication.primaryScreen()
    dpr = screen.devicePixelRatio() if screen else 1.0
    pixmap = QPixmap(round(size * dpr), round(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.scale(dpr, dpr)
    draw_icon(painter, name, color, size)
    painter.end()
    return QIcon(pixmap)


def make_app_icon(size: int = 64) -> QIcon:
    """Иконка приложения: фиолетовый квадрат с фирменным светлым знаком."""
    screen = QApplication.primaryScreen()
    dpr = screen.devicePixelRatio() if screen else 1.0
    pixmap = QPixmap(round(size * dpr), round(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(dpr, dpr)

    painter.fillRect(QRectF(0, 0, size, size), QColor("#573F61"))
    painter.fillRect(QRectF(size * 0.22, size * 0.22, size * 0.38, size * 0.38), QColor("#D9D9D9"))
    painter.fillRect(QRectF(size * 0.64, size * 0.64, size * 0.14, size * 0.14), QColor("#A9C46C"))
    painter.end()
    return QIcon(pixmap)


def avatar_pixmap(size: int, background: str, silhouette: str, border: str | None = None) -> QPixmap:
    """Аватар-«ключик» из UI-кита: квадрат, голова и плечи."""
    screen = QApplication.primaryScreen()
    dpr = screen.devicePixelRatio() if screen else 1.0
    pixmap = QPixmap(round(size * dpr), round(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(dpr, dpr)
    painter.fillRect(QRectF(0, 0, size, size), QColor(background))

    if border:
        pen = QPen(QColor(border))
        pen.setWidthF(max(2.0, size * 0.05))
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        inset = max(1.0, size * 0.03)
        painter.drawRect(QRectF(inset, inset, size - inset * 2, size - inset * 2))

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(silhouette))
    head_r = size * 0.14
    painter.drawEllipse(QPointF(size / 2, size * 0.36), head_r, head_r)

    body = QPainterPath()
    body.moveTo(size * 0.50, size * 0.46)
    body.cubicTo(size * 0.38, size * 0.48, size * 0.33, size * 0.60, size * 0.31, size * 0.82)
    body.lineTo(size * 0.69, size * 0.82)
    body.cubicTo(size * 0.67, size * 0.60, size * 0.62, size * 0.48, size * 0.50, size * 0.46)
    body.closeSubpath()
    painter.drawPath(body)
    painter.end()
    return pixmap
