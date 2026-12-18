"""
Kolaj Stüdyosu (PySide6 + Pillow)
---------------------------------
Birden fazla resmi kırpmadan ve küçültmeden, tam 1:1 orijinal piksel
boyutlarıyla birleştiren masaüstü kolaj uygulaması.

Kurulum:
    pip install PySide6 Pillow

Çalıştırma:
    python kolaj_studyosu.py
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageQt
from PySide6.QtCore import Qt, QPointF, QRectF, QSize, QThread, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsItem,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)


SUPPORTED_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff")

DARK_QSS = """
QMainWindow, QWidget {
    background-color: #0d0f14;
    color: #f1f5f9;
    font-family: "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 12px;
}
QFrame#panel {
    background-color: #151821;
    border: 1px solid #282d3d;
    border-radius: 10px;
}
QFrame#headerBar {
    background-color: #151821;
    border-bottom: 1px solid #282d3d;
}
QFrame#card {
    background-color: #1c202c;
    border: 1px solid #282d3d;
    border-radius: 8px;
}
QLabel#sectionTitle {
    color: #94a3b8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.6px;
}
QLabel#badge {
    background-color: #1c202c;
    border: 1px solid #282d3d;
    border-radius: 12px;
    padding: 4px 12px;
    color: #e2e8f0;
    font-weight: 600;
}
QLabel#accentPill {
    background-color: rgba(16, 185, 129, 0.14);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 10px;
    font-weight: 600;
}
QPushButton {
    background-color: #1c202c;
    border: 1px solid #282d3d;
    border-radius: 7px;
    padding: 6px 10px;
    color: #e2e8f0;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #252b3b;
    border-color: #3b435c;
}
QPushButton:pressed {
    background-color: #191d28;
}
QPushButton:disabled {
    color: #64748b;
    background-color: #161922;
    border-color: #222634;
}
QPushButton#primaryBtn {
    background-color: #6366f1;
    border: 1px solid #818cf8;
    color: #ffffff;
    font-weight: 600;
    padding: 7px 14px;
}
QPushButton#primaryBtn:hover {
    background-color: #4f46e5;
}
QPushButton#primaryBtn:disabled {
    background-color: #312e81;
    border-color: #3730a3;
    color: #94a3b8;
}
QPushButton#dangerBtn:hover {
    background-color: rgba(244, 63, 94, 0.18);
    border-color: rgba(244, 63, 94, 0.5);
    color: #fda4af;
}
QPushButton[mode="true"]:checked {
    background-color: rgba(99, 102, 241, 0.22);
    border: 1px solid #6366f1;
    color: #c7d2fe;
}
QListWidget {
    background-color: #10131a;
    border: 1px solid #282d3d;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}
QListWidget::item {
    background-color: #1c202c;
    border: 1px solid #282d3d;
    border-radius: 7px;
    margin: 2px 0;
    padding: 6px;
}
QListWidget::item:selected {
    background-color: rgba(99, 102, 241, 0.2);
    border: 1px solid #6366f1;
}
QSlider::groove:horizontal {
    height: 5px;
    background: #282d3d;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    background: #818cf8;
    border: 2px solid #0d0f14;
    border-radius: 7px;
}
QSlider::sub-page:horizontal {
    background: #6366f1;
    border-radius: 3px;
}
QSpinBox, QComboBox {
    background-color: #0d0f14;
    border: 1px solid #282d3d;
    border-radius: 6px;
    padding: 4px 8px;
    color: #f1f5f9;
}
QSpinBox:focus, QComboBox:focus {
    border-color: #6366f1;
}
QScrollArea {
    border: none;
    background: transparent;
}
QGraphicsView {
    background-color: #0d0f14;
    border: 1px solid #282d3d;
    border-radius: 10px;
}
QStatusBar {
    background-color: #151821;
    border-top: 1px solid #282d3d;
    color: #94a3b8;
    font-size: 11px;
}
"""


@dataclass
class CollageItem:
    item_id: int
    name: str
    image: Image.Image  # RGBA orijinal boyutlu PIL görsel
    rotation: int = 0   # 0, 90, 180, 270 (saat yönü)
    x: int = 0          # serbest mod X (px)
    y: int = 0          # serbest mod Y (px)

    @property
    def effective_size(self) -> Tuple[int, int]:
        if self.rotation % 180 != 0:
            return self.image.height, self.image.width
        return self.image.width, self.image.height

    def rotated_image(self) -> Image.Image:
        if self.rotation % 360 == 0:
            return self.image
        # PIL.rotate saat yönünün tersine döner, o yüzden negatif açı kullanıyoruz
        return self.image.rotate(-self.rotation, expand=True)


@dataclass
class PlacedRect:
    item: CollageItem
    x: int
    y: int
    w: int
    h: int


@dataclass
class LayoutResult:
    width: int
    height: int
    rects: List[PlacedRect]


def make_checkerboard_pixmap(size: int = 24, c1: str = "#1a1d26", c2: str = "#252936") -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(QColor(c1))
    painter = QPainter(pm)
    half = size // 2
    painter.fillRect(0, 0, half, half, QColor(c2))
    painter.fillRect(half, half, half, half, QColor(c2))
    painter.end()
    return pm


def apply_rounded_corners(img: Image.Image, radius: int) -> Image.Image:
    if radius <= 0:
        return img
    w, h = img.size
    r = min(radius, w // 2, h // 2)
    if r <= 0:
        return img
    # Yumuşak kenarlar için 2x süper örnekleme maskesi
    scale = 2
    mask = Image.new("L", (w * scale, h * scale), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, w * scale - 1, h * scale - 1), radius=r * scale, fill=255)
    mask = mask.resize((w, h), Image.Resampling.LANCZOS)

    out = img.convert("RGBA").copy()
    existing_alpha = out.getchannel("A")
    # Mevcut şeffaflıkla birleştir (min)
    combined = Image.eval(existing_alpha, lambda a: a)
    from PIL import ImageChops
    combined = ImageChops.multiply(existing_alpha, mask)
    out.putalpha(combined)
    return out


def compute_shelf_pack(
    items: List[CollageItem],
    gap: int,
    pad: int,
    shape: str,
) -> LayoutResult:
    order = [(it, *it.effective_size) for it in items]
    order.sort(key=lambda t: (-t[2], -t[1]))

    total_area = sum((w + gap) * (h + gap) for _, w, h in order)
    max_single_w = max(w for _, w, _ in order)
    factor = 1.05
    if shape == "wide":
        factor = 1.55
    elif shape == "tall":
        factor = 0.72

    target_w = max(max_single_w, int(round(math.sqrt(max(1, total_area)) * factor)))

    x = 0
    y = 0
    shelf_h = 0
    used_w = 0
    placed_map = {}

    for it, w, h in order:
        if x > 0 and x + w > target_w:
            y += shelf_h + gap
            x = 0
            shelf_h = 0
        placed_map[it.item_id] = PlacedRect(it, x + pad, y + pad, w, h)
        x += w + gap
        if x - gap > used_w:
            used_w = x - gap
        if h > shelf_h:
            shelf_h = h

    used_h = y + shelf_h
    rects = [placed_map[it.item_id] for it in items]
    return LayoutResult(width=used_w + pad * 2, height=used_h + pad * 2, rects=rects)


def compute_layout(
    items: List[CollageItem],
    mode: str,
    grid_cols: int,
    pack_shape: str,
    align_h: str,
    align_v: str,
    gap: int,
    pad: int,
) -> LayoutResult:
    if not items:
        return LayoutResult(0, 0, [])

    sizes = [it.effective_size for it in items]

    if mode == "horizontal":
        total_w = sum(w for w, _ in sizes) + gap * (len(items) - 1) + pad * 2
        max_h = max(h for _, h in sizes)
        cx = pad
        rects = []
        for it, (w, h) in zip(items, sizes):
            if align_v == "center":
                cy = pad + (max_h - h) // 2
            elif align_v == "end":
                cy = pad + (max_h - h)
            else:
                cy = pad
            rects.append(PlacedRect(it, cx, cy, w, h))
            cx += w + gap
        return LayoutResult(total_w, max_h + pad * 2, rects)

    if mode == "vertical":
        max_w = max(w for w, _ in sizes)
        total_h = sum(h for _, h in sizes) + gap * (len(items) - 1) + pad * 2
        cy = pad
        rects = []
        for it, (w, h) in zip(items, sizes):
            if align_h == "center":
                cx = pad + (max_w - w) // 2
            elif align_h == "end":
                cx = pad + (max_w - w)
            else:
                cx = pad
            rects.append(PlacedRect(it, cx, cy, w, h))
            cy += h + gap
        return LayoutResult(max_w + pad * 2, total_h, rects)

    if mode == "grid":
        cols = max(1, min(grid_cols, len(items)))
        rows = math.ceil(len(items) / cols)
        col_widths = [0] * cols
        row_heights = [0] * rows
        for i, (w, h) in enumerate(sizes):
            c = i % cols
            r = i // cols
            col_widths[c] = max(col_widths[c], w)
            row_heights[r] = max(row_heights[r], h)

        col_offsets = []
        cx = pad
        for cw in col_widths:
            col_offsets.append(cx)
            cx += cw + gap

        row_offsets = []
        ry = pad
        for rh in row_heights:
            row_offsets.append(ry)
            ry += rh + gap

        total_w = sum(col_widths) + gap * (cols - 1) + pad * 2
        total_h = sum(row_heights) + gap * (rows - 1) + pad * 2

        rects = []
        for i, (it, (w, h)) in enumerate(zip(items, sizes)):
            c = i % cols
            r = i // cols
            x = col_offsets[c]
            y = row_offsets[r]
            if align_h == "center":
                x += (col_widths[c] - w) // 2
            elif align_h == "end":
                x += col_widths[c] - w
            if align_v == "center":
                y += (row_heights[r] - h) // 2
            elif align_v == "end":
                y += row_heights[r] - h
            rects.append(PlacedRect(it, x, y, w, h))
        return LayoutResult(total_w, total_h, rects)

    if mode == "pack":
        return compute_shelf_pack(items, gap, pad, pack_shape)

    # freeform
    min_x = min(it.x for it in items)
    min_y = min(it.y for it in items)
    max_x = max(it.x + sizes[i][0] for i, it in enumerate(items))
    max_y = max(it.y + sizes[i][1] for i, it in enumerate(items))
    total_w = max(1, (max_x - min_x) + pad * 2)
    total_h = max(1, (max_y - min_y) + pad * 2)
    rects = [
        PlacedRect(it, it.x - min_x + pad, it.y - min_y + pad, sizes[i][0], sizes[i][1])
        for i, it in enumerate(items)
    ]
    return LayoutResult(total_w, total_h, rects)


def render_collage_pil(
    layout: LayoutResult,
    radius: int,
    bg_color: Optional[Tuple[int, int, int, int]],
    force_opaque: bool = False,
) -> Image.Image:
    """Tüm görselleri 1:1 doğal boyutlarıyla Pillow görüntüsüne birleştirir."""
    if bg_color is None:
        if force_opaque:
            base = Image.new("RGBA", (layout.width, layout.height), (255, 255, 255, 255))
        else:
            base = Image.new("RGBA", (layout.width, layout.height), (0, 0, 0, 0))
    else:
        base = Image.new("RGBA", (layout.width, layout.height), bg_color)

    for rect in layout.rects:
        img = rect.item.rotated_image().convert("RGBA")
        if radius > 0:
            img = apply_rounded_corners(img, radius)
        base.alpha_composite(img, (int(rect.x), int(rect.y)))

    return base


def pil_to_qpixmap(pil_img: Image.Image) -> QPixmap:
    qimg = ImageQt.ImageQt(pil_img.convert("RGBA"))
    return QPixmap.fromImage(qimg)


def generate_demo_pil_image(w: int, h: int, c1: Tuple[int, int, int], c2: Tuple[int, int, int], label: str) -> Image.Image:
    img = Image.new("RGBA", (w, h), (*c1, 255))
    draw = ImageDraw.Draw(img)
    # Yumuşak dikey/yatay degrade
    for y in range(0, h, 2):
        t = y / max(1, h - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255), width=2)

    # Dekoratif daireler (yarı saydam katman)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    r1 = int(min(w, h) * 0.28)
    r2 = int(min(w, h) * 0.34)
    od.ellipse((w * 0.2 - r1, h * 0.25 - r1, w * 0.2 + r1, h * 0.25 + r1), fill=(255, 255, 255, 22))
    od.ellipse((w * 0.84 - r2, h * 0.78 - r2, w * 0.84 + r2, h * 0.78 + r2), fill=(255, 255, 255, 22))
    margin = 24
    border_w = max(4, int(min(w, h) * 0.012))
    od.rectangle((margin, margin, w - margin, h - margin), outline=(255, 255, 255, 85), width=border_w)
    img = Image.alpha_composite(img, overlay)

    draw = ImageDraw.Draw(img)
    font_size = max(24, int(min(w, h) * 0.11))
    sub_size = max(16, int(font_size * 0.6))
    font_main = ImageFont.load_default()
    font_sub = ImageFont.load_default()
    for font_name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            font_main = ImageFont.truetype(font_name, font_size)
            font_sub = ImageFont.truetype(font_name, sub_size)
            break
        except OSError:
            continue

    dims_text = f"{w} x {h} px"
    bbox1 = draw.textbbox((0, 0), label, font=font_main)
    tw1, th1 = bbox1[2] - bbox1[0], bbox1[3] - bbox1[1]
    bbox2 = draw.textbbox((0, 0), dims_text, font=font_sub)
    tw2, th2 = bbox2[2] - bbox2[0], bbox2[3] - bbox2[1]

    draw.text(((w - tw1) / 2, (h - th1) / 2 - th2 * 0.8), label, font=font_main, fill=(255, 255, 255, 255))
    draw.text(((w - tw2) / 2, (h - th2) / 2 + th1 * 0.6), dims_text, font=font_sub, fill=(255, 255, 255, 230))
    return img


class ExportWorker(QThread):
    finished_ok = Signal(str, int, int, float)
    failed = Signal(str)

    def __init__(
        self,
        path: str,
        layout: LayoutResult,
        radius: int,
        bg_color: Optional[Tuple[int, int, int, int]],
        fmt: str,
        quality: int,
    ) -> None:
        super().__init__()
        self.path = path
        self.layout = layout
        self.radius = radius
        self.bg_color = bg_color
        self.fmt = fmt
        self.quality = quality

    def run(self) -> None:
        try:
            force_opaque = self.fmt == "JPEG"
            img = render_collage_pil(self.layout, self.radius, self.bg_color, force_opaque=force_opaque)
            if self.fmt == "JPEG":
                img.convert("RGB").save(self.path, format="JPEG", quality=self.quality, optimize=True)
            elif self.fmt == "WEBP":
                img.save(self.path, format="WEBP", quality=self.quality, method=6)
            else:
                img.save(self.path, format="PNG", compress_level=6)
            size_mb = os.path.getsize(self.path) / (1024 * 1024)
            self.finished_ok.emit(self.path, self.layout.width, self.layout.height, size_mb)
        except Exception as exc:
            self.failed.emit(str(exc))


class DraggableCollageItem(QGraphicsPixmapItem):
    """Serbest modda sürüklenebilen 1:1 boyutlu tuval öğesi."""

    def __init__(self, collage_item: CollageItem, pixmap: QPixmap, on_moved, on_selected) -> None:
        super().__init__(pixmap)
        self.collage_item = collage_item
        self._on_moved = on_moved
        self._on_selected = on_selected
        self.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mousePressEvent(self, event) -> None:
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self._on_selected(self.collage_item.item_id)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)
        pos = self.pos()
        self.collage_item.x = int(round(pos.x()))
        self.collage_item.y = int(round(pos.y()))
        self._on_moved(self.collage_item.item_id)


class CollageView(QGraphicsView):
    files_dropped = Signal(list)

    def __init__(self, scene: QGraphicsScene, parent=None) -> None:
        super().__init__(scene, parent)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setAcceptDrops(True)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.zoom_mode = "fit"
        self.scale_factor = 1.0

    def wheelEvent(self, event: QWheelEvent) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
            self.zoom_mode = "manual"
            new_scale = max(0.03, min(4.0, self.scale_factor * factor))
            self.resetTransform()
            self.scale(new_scale, new_scale)
            self.scale_factor = new_scale
            event.accept()
            return
        super().wheelEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if event.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
            if paths:
                self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)


class CollageMainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Kolaj Stüdyosu — Orijinal Boyutlu Kolaj Aracı (PySide6)")
        self.resize(1360, 820)
        self.setMinimumSize(940, 620)
        self.setAcceptDrops(True)

        self.items: List[CollageItem] = []
        self._next_id = 1
        self.mode = "horizontal"
        self.grid_cols = 2
        self.pack_shape = "square"
        self.align_h = "center"
        self.align_v = "center"
        self.gap = 16
        self.padding = 24
        self.radius = 0
        self.bg_mode: str = "transparent"  # "transparent" | "#RRGGBB"
        self.export_format = "PNG"
        self.quality = 95
        self.selected_id: Optional[int] = None
        self.current_layout = LayoutResult(0, 0, [])
        self._worker: Optional[ExportWorker] = None
        self._syncing_spin = False

        self._build_ui()
        self._update_controls_visibility()
        self._refresh_all()

    # ---------- UI İnşası ----------
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Üst çubuk
        header = QFrame()
        header.setObjectName("headerBar")
        header.setFixedHeight(58)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 8, 16, 8)
        hl.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        lbl_title = QLabel("Kolaj Stüdyosu")
        lbl_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #f8fafc;")
        lbl_sub = QLabel("1:1 orijinal piksel boyutu · kırpmasız · PySide6")
        lbl_sub.setStyleSheet("font-size: 11px; color: #94a3b8;")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)
        hl.addLayout(title_box)

        hl.addStretch(1)

        self.lbl_badge = QLabel("0 × 0 px  ·  0.00 MP  ·  0 resim")
        self.lbl_badge.setObjectName("badge")
        hl.addWidget(self.lbl_badge)

        hl.addStretch(1)

        self.btn_export = QPushButton("Tam Boyut İndir / Kaydet")
        self.btn_export.setObjectName("primaryBtn")
        self.btn_export.setEnabled(False)
        self.btn_export.clicked.connect(self._export_collage)
        hl.addWidget(self.btn_export)

        root.addWidget(header)

        # 3 panelli ana alan
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setContentsMargins(10, 10, 10, 10)
        splitter.setHandleWidth(8)

        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_center_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([290, 760, 300])

        root.addWidget(splitter, 1)

        # Durum çubuğu
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Hazır — Resim dosyalarını sürükleyip bırakabilir veya 'Resim Ekle' butonunu kullanabilirsiniz.")

    def _build_left_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setMinimumWidth(250)
        panel.setMaximumWidth(380)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)

        btn_add = QPushButton("+ Resim Ekle")
        btn_add.setObjectName("primaryBtn")
        btn_add.clicked.connect(self._pick_files)
        lay.addWidget(btn_add)

        row_tools = QHBoxLayout()
        row_tools.setSpacing(6)
        btn_demo = QPushButton("Örnek Resimler")
        btn_demo.clicked.connect(self._load_demo_images)
        self.btn_clear = QPushButton("Temizle")
        self.btn_clear.setObjectName("dangerBtn")
        self.btn_clear.setEnabled(False)
        self.btn_clear.clicked.connect(self._clear_all)
        row_tools.addWidget(btn_demo, 1)
        row_tools.addWidget(self.btn_clear)
        lay.addLayout(row_tools)

        hdr = QHBoxLayout()
        lbl = QLabel("RESİM LİSTESİ")
        lbl.setObjectName("sectionTitle")
        self.lbl_count = QLabel("0 dosya")
        self.lbl_count.setStyleSheet("color: #94a3b8; font-size: 11px;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        hdr.addWidget(self.lbl_count)
        lay.addLayout(hdr)

        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(44, 44))
        self.list_widget.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list_widget.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list_widget.model().rowsMoved.connect(self._on_list_reordered)
        self.list_widget.currentRowChanged.connect(self._on_list_selection_changed)
        lay.addWidget(self.list_widget, 1)

        # Liste içi hızlı aksiyon butonları
        actions = QGridLayout()
        actions.setSpacing(6)
        self.btn_up = QPushButton("↑ Yukarı")
        self.btn_down = QPushButton("↓ Aşağı")
        self.btn_rotate = QPushButton("⟳ 90° Döndür")
        self.btn_remove = QPushButton("✕ Kaldır")
        self.btn_remove.setObjectName("dangerBtn")

        self.btn_up.clicked.connect(lambda: self._move_selected(-1))
        self.btn_down.clicked.connect(lambda: self._move_selected(1))
        self.btn_rotate.clicked.connect(self._rotate_selected)
        self.btn_remove.clicked.connect(self._remove_selected)

        actions.addWidget(self.btn_up, 0, 0)
        actions.addWidget(self.btn_down, 0, 1)
        actions.addWidget(self.btn_rotate, 1, 0)
        actions.addWidget(self.btn_remove, 1, 1)
        lay.addLayout(actions)

        return panel

    def _build_center_panel(self) -> QWidget:
        wrap = QWidget()
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.scene = QGraphicsScene(self)
        self.view = CollageView(self.scene, self)
        self.view.files_dropped.connect(self._load_paths)
        lay.addWidget(self.view, 1)

        # Alt zoom çubuğu
        bar = QFrame()
        bar.setObjectName("card")
        bar.setFixedHeight(42)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 4, 12, 4)
        bl.setSpacing(8)

        self.lbl_hint = QLabel("Kırpma yok — tüm görseller 1:1 doğal boyutunda birleştirilir. (Ctrl + Tekerlek: Zoom)")
        self.lbl_hint.setStyleSheet("color: #94a3b8; font-size: 11px;")
        bl.addWidget(self.lbl_hint, 1)

        btn_zoom_out = QPushButton("−")
        btn_zoom_out.setFixedWidth(30)
        btn_zoom_out.clicked.connect(lambda: self._step_zoom(0.8))
        self.lbl_zoom = QLabel("Sığdır")
        self.lbl_zoom.setFixedWidth(84)
        self.lbl_zoom.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_zoom.setStyleSheet("font-weight: 600; color: #c7d2fe;")
        btn_zoom_in = QPushButton("+")
        btn_zoom_in.setFixedWidth(30)
        btn_zoom_in.clicked.connect(lambda: self._step_zoom(1.25))
        btn_fit = QPushButton("Sığdır")
        btn_fit.clicked.connect(self._zoom_fit)
        btn_100 = QPushButton("%100")
        btn_100.clicked.connect(self._zoom_100)

        for w in (btn_zoom_out, self.lbl_zoom, btn_zoom_in, btn_fit, btn_100):
            bl.addWidget(w)

        lay.addWidget(bar)
        return wrap

    def _build_right_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setMinimumWidth(265)
        panel.setMaximumWidth(360)

        outer = QVBoxLayout(panel)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(14)

        # Yerleşim Modu
        mh = QHBoxLayout()
        lbl_m = QLabel("YERLEŞİM MODU")
        lbl_m.setObjectName("sectionTitle")
        pill = QLabel("1:1 Orijinal")
        pill.setObjectName("accentPill")
        mh.addWidget(lbl_m)
        mh.addStretch()
        mh.addWidget(pill)
        lay.addLayout(mh)

        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        mg = QGridLayout()
        mg.setSpacing(6)
        modes = [
            ("horizontal", "Yan Yana", 0, 0, 1, 1),
            ("vertical", "Alt Alta", 0, 1, 1, 1),
            ("grid", "Izgara", 1, 0, 1, 1),
            ("pack", "Otomatik Paket", 1, 1, 1, 1),
            ("free", "Serbest Yerleşim (Sürükle & Bırak)", 2, 0, 1, 2),
        ]
        for key, text, r, c, rs, cs in modes:
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setProperty("mode", "true")
            btn.setChecked(key == self.mode)
            btn.clicked.connect(lambda _chk, k=key: self._set_mode(k))
            self.mode_group.addButton(btn)
            mg.addWidget(btn, r, c, rs, cs)
        lay.addLayout(mg)

        # Izgara sütun sayısı
        self.box_grid = QWidget()
        gl = QHBoxLayout(self.box_grid)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.addWidget(QLabel("Sütun Sayısı"))
        self.spin_cols = QSpinBox()
        self.spin_cols.setRange(1, 12)
        self.spin_cols.setValue(self.grid_cols)
        self.spin_cols.valueChanged.connect(self._on_grid_cols_changed)
        gl.addWidget(self.spin_cols)
        lay.addWidget(self.box_grid)

        # Otomatik paket hedef şekli
        self.box_pack = QWidget()
        pl = QHBoxLayout(self.box_pack)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.addWidget(QLabel("Hedef Şekil"))
        self.combo_pack = QComboBox()
        self.combo_pack.addItem("Karemsi", "square")
        self.combo_pack.addItem("Geniş", "wide")
        self.combo_pack.addItem("Dikey", "tall")
        self.combo_pack.currentIndexChanged.connect(self._on_pack_shape_changed)
        pl.addWidget(self.combo_pack)
        lay.addWidget(self.box_pack)

        # Serbest yerleşim kontrolleri
        self.box_free = QFrame()
        self.box_free.setObjectName("card")
        fl = QVBoxLayout(self.box_free)
        fl.setContentsMargins(10, 10, 10, 10)
        fl.setSpacing(8)
        self.lbl_free_name = QLabel("Seçili görsel: —")
        self.lbl_free_name.setStyleSheet("color: #c7d2fe; font-weight: 600;")
        fl.addWidget(self.lbl_free_name)

        xy_row = QHBoxLayout()
        xy_row.addWidget(QLabel("X:"))
        self.spin_fx = QSpinBox()
        self.spin_fx.setRange(-100000, 100000)
        self.spin_fx.valueChanged.connect(self._on_free_xy_changed)
        xy_row.addWidget(self.spin_fx, 1)
        xy_row.addWidget(QLabel("Y:"))
        self.spin_fy = QSpinBox()
        self.spin_fy.setRange(-100000, 100000)
        self.spin_fy.valueChanged.connect(self._on_free_xy_changed)
        xy_row.addWidget(self.spin_fy, 1)
        fl.addLayout(xy_row)

        z_row = QHBoxLayout()
        btn_front = QPushButton("Öne Getir")
        btn_front.clicked.connect(lambda: self._reorder_z(True))
        btn_back = QPushButton("Arkaya At")
        btn_back.clicked.connect(lambda: self._reorder_z(False))
        z_row.addWidget(btn_front)
        z_row.addWidget(btn_back)
        fl.addLayout(z_row)

        btn_reset_free = QPushButton("Otomatik Hizala")
        btn_reset_free.clicked.connect(self._reset_free_positions)
        fl.addWidget(btn_reset_free)
        lay.addWidget(self.box_free)

        # Hizalama
        self.box_align = QWidget()
        al = QVBoxLayout(self.box_align)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(8)
        la = QLabel("HİZALAMA")
        la.setObjectName("sectionTitle")
        al.addWidget(la)

        self.row_align_h = QWidget()
        ahl = QHBoxLayout(self.row_align_h)
        ahl.setContentsMargins(0, 0, 0, 0)
        ahl.addWidget(QLabel("Yatay"))
        self.combo_align_h = QComboBox()
        self.combo_align_h.addItem("Sol", "start")
        self.combo_align_h.addItem("Orta", "center")
        self.combo_align_h.addItem("Sağ", "end")
        self.combo_align_h.setCurrentIndex(1)
        self.combo_align_h.currentIndexChanged.connect(self._on_align_changed)
        ahl.addWidget(self.combo_align_h, 1)
        al.addWidget(self.row_align_h)

        self.row_align_v = QWidget()
        avl = QHBoxLayout(self.row_align_v)
        avl.setContentsMargins(0, 0, 0, 0)
        avl.addWidget(QLabel("Dikey"))
        self.combo_align_v = QComboBox()
        self.combo_align_v.addItem("Üst", "start")
        self.combo_align_v.addItem("Orta", "center")
        self.combo_align_v.addItem("Alt", "end")
        self.combo_align_v.setCurrentIndex(1)
        self.combo_align_v.currentIndexChanged.connect(self._on_align_changed)
        avl.addWidget(self.combo_align_v, 1)
        al.addWidget(self.row_align_v)
        lay.addWidget(self.box_align)

        # Boşluklar
        ls = QLabel("BOŞLUKLAR VE KÖŞE")
        ls.setObjectName("sectionTitle")
        lay.addWidget(ls)

        self.slider_gap, self.lbl_gap = self._add_slider_row(lay, "Resimler Arası", 0, 250, self.gap, "px")
        self.slider_gap.valueChanged.connect(lambda v: self._on_spacing_changed("gap", v))

        self.slider_pad, self.lbl_pad = self._add_slider_row(lay, "Dış Kenar Boşluğu", 0, 250, self.padding, "px")
        self.slider_pad.valueChanged.connect(lambda v: self._on_spacing_changed("padding", v))

        self.slider_rad, self.lbl_rad = self._add_slider_row(lay, "Köşe Yuvarlatma", 0, 150, self.radius, "px")
        self.slider_rad.valueChanged.connect(lambda v: self._on_spacing_changed("radius", v))

        # Arka plan
        lb = QLabel("ARKA PLAN")
        lb.setObjectName("sectionTitle")
        lay.addWidget(lb)

        bgr = QHBoxLayout()
        bgr.setSpacing(6)
        btn_bg_tr = QPushButton("Şeffaf")
        btn_bg_tr.clicked.connect(lambda: self._set_bg("transparent"))
        btn_bg_w = QPushButton("Beyaz")
        btn_bg_w.clicked.connect(lambda: self._set_bg("#ffffff"))
        btn_bg_b = QPushButton("Siyah")
        btn_bg_b.clicked.connect(lambda: self._set_bg("#000000"))
        btn_bg_pick = QPushButton("Renk...")
        btn_bg_pick.clicked.connect(self._pick_bg_color)
        for b in (btn_bg_tr, btn_bg_w, btn_bg_b, btn_bg_pick):
            bgr.addWidget(b)
        lay.addLayout(bgr)

        self.lbl_bg_info = QLabel("Aktif: Şeffaf (PNG/WebP)")
        self.lbl_bg_info.setStyleSheet("color: #94a3b8; font-size: 11px;")
        lay.addWidget(self.lbl_bg_info)

        # Dışa Aktarma
        le = QLabel("DIŞA AKTARMA")
        le.setObjectName("sectionTitle")
        lay.addWidget(le)

        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel("Format"))
        self.combo_format = QComboBox()
        self.combo_format.addItems(["PNG", "JPEG", "WEBP"])
        self.combo_format.currentTextChanged.connect(self._on_format_changed)
        fmt_row.addWidget(self.combo_format, 1)
        lay.addLayout(fmt_row)

        self.box_quality = QWidget()
        ql = QVBoxLayout(self.box_quality)
        ql.setContentsMargins(0, 0, 0, 0)
        self.slider_quality, self.lbl_quality = self._add_slider_row(ql, "Kalite", 10, 100, self.quality, "%")
        self.slider_quality.valueChanged.connect(self._on_quality_changed)
        lay.addWidget(self.box_quality)

        # Özet kartı
        summary = QFrame()
        summary.setObjectName("card")
        sl = QGridLayout(summary)
        sl.setContentsMargins(10, 10, 10, 10)
        sl.setVerticalSpacing(6)
        sl.addWidget(QLabel("Çıktı Boyutu:"), 0, 0)
        self.lbl_sum_dims = QLabel("0 × 0 px")
        self.lbl_sum_dims.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.lbl_sum_dims.setStyleSheet("font-weight: 700; color: #f8fafc;")
        sl.addWidget(self.lbl_sum_dims, 0, 1)

        sl.addWidget(QLabel("Toplam Piksel:"), 1, 0)
        self.lbl_sum_mp = QLabel("0.00 MP")
        self.lbl_sum_mp.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.lbl_sum_mp.setStyleSheet("font-weight: 600; color: #a5b4fc;")
        sl.addWidget(self.lbl_sum_mp, 1, 1)

        sl.addWidget(QLabel("Ölçek:"), 2, 0)
        lbl_scale = QLabel("1:1 (Kayıpsız)")
        lbl_scale.setAlignment(Qt.AlignmentFlag.AlignRight)
        lbl_scale.setStyleSheet("font-weight: 600; color: #34d399;")
        sl.addWidget(lbl_scale, 2, 1)
        lay.addWidget(summary)

        lay.addStretch(1)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        return panel

    def _add_slider_row(
        self, parent_layout: QVBoxLayout, label_text: str, mn: int, mx: int, val: int, unit: str
    ) -> Tuple[QSlider, QLabel]:
        top = QHBoxLayout()
        top.addWidget(QLabel(label_text))
        val_lbl = QLabel(f"{val} {unit}" if unit == "px" else f"{unit}{val}")
        val_lbl.setStyleSheet("color: #a5b4fc; font-weight: 600;")
        top.addStretch()
        top.addWidget(val_lbl)
        parent_layout.addLayout(top)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(mn, mx)
        slider.setValue(val)
        parent_layout.addWidget(slider)
        return slider, val_lbl

    # ---------- Dosya & Örnek Görsel İşlemleri ----------
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if event.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
            self._load_paths(paths)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def _pick_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Kolaj için resim seçin",
            "",
            "Görseller (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tif *.tiff);;Tüm Dosyalar (*.*)",
        )
        if files:
            self._load_paths(files)

    def _load_paths(self, paths: List[str]) -> None:
        added = 0
        errors = []
        for path in paths:
            if not os.path.isfile(path):
                continue
            ext = os.path.splitext(path)[1].lower()
            if ext not in SUPPORTED_EXTS:
                continue
            try:
                img = Image.open(path)
                img = ImageOps.exif_transpose(img).convert("RGBA")
                item = CollageItem(
                    item_id=self._next_id,
                    name=os.path.basename(path),
                    image=img,
                )
                self._next_id += 1
                self.items.append(item)
                if self.selected_id is None:
                    self.selected_id = item.item_id
                if self.mode == "free":
                    self._place_new_free_item(item)
                added += 1
            except Exception as exc:
                errors.append(f"{os.path.basename(path)}: {exc}")

        if added:
            if self.mode == "free" and len(self.items) == added:
                self._seed_free_positions()
            self._refresh_all()
            self.status.showMessage(f"{added} resim orijinal boyutuyla eklendi.")
        if errors:
            QMessageBox.warning(self, "Bazı dosyalar açılamadı", "\n".join(errors[:8]))

    def _load_demo_images(self) -> None:
        specs = [
            ("manzara-1200x800.png", 1200, 800, (49, 46, 129), (6, 182, 212), "MANZARA"),
            ("portre-720x1080.png", 720, 1080, (131, 24, 67), (249, 115, 22), "PORTRE"),
            ("kare-900x900.png", 900, 900, (6, 78, 59), (16, 185, 129), "KARE"),
            ("panorama-1400x520.png", 1400, 520, (76, 29, 149), (236, 72, 153), "PANORAMA"),
        ]
        for name, w, h, c1, c2, label in specs:
            img = generate_demo_pil_image(w, h, c1, c2, label)
            item = CollageItem(item_id=self._next_id, name=name, image=img)
            self._next_id += 1
            self.items.append(item)
            if self.selected_id is None:
                self.selected_id = item.item_id
        if self.mode == "free":
            self._seed_free_positions()
        self._refresh_all()
        self.status.showMessage("4 farklı orijinal boyutta örnek görsel yüklendi.")

    def _clear_all(self) -> None:
        self.items.clear()
        self.selected_id = None
        self.view.zoom_mode = "fit"
        self._refresh_all()
        self.status.showMessage("Tüm görseller temizlendi.")

    # ---------- Kontroller & Durum Değişiklikleri ----------
    def _set_mode(self, new_mode: str) -> None:
        prev = self.mode
        self.mode = new_mode
        if new_mode == "free" and prev != "free" and self.items:
            for r in self.current_layout.rects:
                r.item.x = r.x
                r.item.y = r.y
        self._update_controls_visibility()
        self._refresh_scene()

    def _update_controls_visibility(self) -> None:
        self.box_grid.setVisible(self.mode == "grid")
        self.box_pack.setVisible(self.mode == "pack")
        self.box_free.setVisible(self.mode == "free")
        self.box_align.setVisible(self.mode not in ("pack", "free"))
        self.row_align_h.setVisible(self.mode != "horizontal")
        self.row_align_v.setVisible(self.mode != "vertical")
        self.box_quality.setVisible(self.export_format != "PNG")

    def _on_grid_cols_changed(self, value: int) -> None:
        self.grid_cols = value
        self._refresh_scene()

    def _on_pack_shape_changed(self) -> None:
        self.pack_shape = self.combo_pack.currentData()
        self._refresh_scene()

    def _on_align_changed(self) -> None:
        self.align_h = self.combo_align_h.currentData()
        self.align_v = self.combo_align_v.currentData()
        self._refresh_scene()

    def _on_spacing_changed(self, field: str, value: int) -> None:
        setattr(self, field, value)
        if field == "gap":
            self.lbl_gap.setText(f"{value} px")
        elif field == "padding":
            self.lbl_pad.setText(f"{value} px")
        elif field == "radius":
            self.lbl_rad.setText(f"{value} px")
        self._refresh_scene()

    def _set_bg(self, bg_val: str) -> None:
        self.bg_mode = bg_val
        if bg_val == "transparent":
            self.lbl_bg_info.setText("Aktif: Şeffaf (PNG/WebP)")
        else:
            self.lbl_bg_info.setText(f"Aktif: {bg_val.upper()}")
        self._refresh_scene()

    def _pick_bg_color(self) -> None:
        initial = QColor("#1e293b") if self.bg_mode == "transparent" else QColor(self.bg_mode)
        color = QColorDialog.getColor(initial, self, "Arka plan rengi seç")
        if color.isValid():
            self._set_bg(color.name())

    def _on_format_changed(self, fmt: str) -> None:
        self.export_format = fmt
        self._update_controls_visibility()

    def _on_quality_changed(self, value: int) -> None:
        self.quality = value
        self.lbl_quality.setText(f"%{value}")

    # ---------- Liste İşlemleri ----------
    def _rebuild_list(self) -> None:
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        sel_row = -1
        for i, it in enumerate(self.items):
            w, h = it.effective_size
            thumb = it.rotated_image().copy()
            thumb.thumbnail((64, 64), Image.Resampling.LANCZOS)
            icon = QIcon(pil_to_qpixmap(thumb))
            li = QListWidgetItem(icon, f"{it.name}\n{w} × {h} px")
            li.setData(Qt.ItemDataRole.UserRole, it.item_id)
            self.list_widget.addItem(li)
            if it.item_id == self.selected_id:
                sel_row = i
        if sel_row >= 0:
            self.list_widget.setCurrentRow(sel_row)
        self.list_widget.blockSignals(False)

        self.lbl_count.setText(f"{len(self.items)} dosya")
        has_items = len(self.items) > 0
        self.btn_clear.setEnabled(has_items)
        self.btn_export.setEnabled(has_items)
        for b in (self.btn_up, self.btn_down, self.btn_rotate, self.btn_remove):
            b.setEnabled(has_items)

    def _on_list_reordered(self) -> None:
        id_map = {it.item_id: it for it in self.items}
        new_order = []
        for i in range(self.list_widget.count()):
            item_id = self.list_widget.item(i).data(Qt.ItemDataRole.UserRole)
            if item_id in id_map:
                new_order.append(id_map[item_id])
        self.items = new_order
        self._refresh_scene()

    def _on_list_selection_changed(self, row: int) -> None:
        if 0 <= row < len(self.items):
            self.selected_id = self.items[row].item_id
        else:
            self.selected_id = None
        self._sync_free_panel()

    def _move_selected(self, delta: int) -> None:
        row = self.list_widget.currentRow()
        if row < 0:
            return
        new_row = row + delta
        if not (0 <= new_row < len(self.items)):
            return
        self.items[row], self.items[new_row] = self.items[new_row], self.items[row]
        self.selected_id = self.items[new_row].item_id
        self._refresh_all()

    def _rotate_selected(self) -> None:
        it = self._get_selected_item()
        if not it:
            return
        it.rotation = (it.rotation + 90) % 360
        self._refresh_all()

    def _remove_selected(self) -> None:
        it = self._get_selected_item()
        if not it:
            return
        self.items = [x for x in self.items if x.item_id != it.item_id]
        self.selected_id = self.items[0].item_id if self.items else None
        self._refresh_all()

    def _get_selected_item(self) -> Optional[CollageItem]:
        for it in self.items:
            if it.item_id == self.selected_id:
                return it
        return None

    # ---------- Serbest Mod Yardımcıları ----------
    def _place_new_free_item(self, item: CollageItem) -> None:
        if len(self.items) == 1:
            item.x, item.y = 0, 0
            return
        max_right = max(
            (o.x + o.effective_size[0] for o in self.items if o.item_id != item.item_id),
            default=0,
        )
        item.x = max_right + self.gap
        item.y = 0

    def _seed_free_positions(self) -> None:
        if not self.items:
            return
        packed = compute_shelf_pack(self.items, self.gap, 0, self.pack_shape)
        for r in packed.rects:
            r.item.x = r.x
            r.item.y = r.y

    def _reset_free_positions(self) -> None:
        self._seed_free_positions()
        self._refresh_scene()

    def _reorder_z(self, to_front: bool) -> None:
        it = self._get_selected_item()
        if not it:
            return
        self.items = [x for x in self.items if x.item_id != it.item_id]
        if to_front:
            self.items.append(it)
        else:
            self.items.insert(0, it)
        self._refresh_all()

    def _sync_free_panel(self) -> None:
        it = self._get_selected_item()
        self._syncing_spin = True
        if it:
            self.lbl_free_name.setText(f"Seçili: {it.name}")
            self.spin_fx.setEnabled(True)
            self.spin_fy.setEnabled(True)
            self.spin_fx.setValue(it.x)
            self.spin_fy.setValue(it.y)
        else:
            self.lbl_free_name.setText("Seçili görsel: —")
            self.spin_fx.setEnabled(False)
            self.spin_fy.setEnabled(False)
        self._syncing_spin = False

    def _on_free_xy_changed(self) -> None:
        if self._syncing_spin:
            return
        it = self._get_selected_item()
        if not it:
            return
        it.x = self.spin_fx.value()
        it.y = self.spin_fy.value()
        self._refresh_scene()

    def _on_item_dragged(self, item_id: int) -> None:
        self.selected_id = item_id
        self._sync_free_panel()
        self._update_metrics_only()

    def _on_canvas_item_selected(self, item_id: int) -> None:
        self.selected_id = item_id
        self._sync_free_panel()

    # ---------- Sahne ve Önizleme Çizimi ----------
    def _refresh_all(self) -> None:
        self._rebuild_list()
        self._refresh_scene()
        self._sync_free_panel()

    def _update_metrics_only(self) -> None:
        layout = compute_layout(
            self.items, self.mode, self.grid_cols, self.pack_shape,
            self.align_h, self.align_v, self.gap, self.padding
        )
        self.current_layout = layout
        mp = (layout.width * layout.height) / 1_000_000.0
        dims = f"{layout.width:,} × {layout.height:,} px".replace(",", ".")
        mp_txt = f"{mp:.1f} MP" if mp >= 10 else f"{mp:.2f} MP"
        self.lbl_badge.setText(f"{dims}  ·  {mp_txt}  ·  {len(self.items)} resim")
        self.lbl_sum_dims.setText(dims)
        self.lbl_sum_mp.setText(mp_txt)

    def _refresh_scene(self) -> None:
        self.scene.clear()
        self._update_metrics_only()
        layout = self.current_layout

        if not self.items:
            text_item = self.scene.addText(
                "Resimlerinizi buraya sürükleyin veya sol panelden 'Resim Ekle'ye tıklayın.\n\n"
                "Test etmek için 'Örnek Resimler' butonunu kullanabilirsiniz."
            )
            text_item.setDefaultTextColor(QColor("#64748b"))
            self.scene.setSceneRect(text_item.boundingRect().adjusted(-40, -40, 40, 40))
            self.view.resetTransform()
            self.view.scale_factor = 1.0
            self.lbl_zoom.setText("Sığdır")
            return

        # Arka plan çerçevesi
        if self.mode == "free":
            self.view.setDragMode(QGraphicsView.DragMode.NoDrag)
            # Serbest modda doğrudan öğeleri sürüklenebilir ekle
            for it in self.items:
                img = it.rotated_image()
                if self.radius > 0:
                    img = apply_rounded_corners(img, self.radius)
                pm = pil_to_qpixmap(img)
                gitem = DraggableCollageItem(it, pm, self._on_item_dragged, self._on_canvas_item_selected)
                gitem.setPos(QPointF(it.x, it.y))
                self.scene.addItem(gitem)
            bounds = self.scene.itemsBoundingRect().adjusted(-self.padding, -self.padding, self.padding, self.padding)
            bg_rect = QGraphicsRectItem(bounds)
            bg_rect.setZValue(-10)
            if self.bg_mode == "transparent":
                bg_rect.setBrush(QBrush(make_checkerboard_pixmap()))
            else:
                bg_rect.setBrush(QBrush(QColor(self.bg_mode)))
            bg_rect.setPen(QPen(QColor("#334155"), 2))
            self.scene.addItem(bg_rect)
            self.scene.setSceneRect(bounds.adjusted(-40, -40, 40, 40))
        else:
            self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            bg_rect = self.scene.addRect(QRectF(0, 0, layout.width, layout.height), QPen(QColor("#334155"), 2))
            if self.bg_mode == "transparent":
                bg_rect.setBrush(QBrush(make_checkerboard_pixmap()))
            else:
                bg_rect.setBrush(QBrush(QColor(self.bg_mode)))

            for rect in layout.rects:
                img = rect.item.rotated_image()
                if self.radius > 0:
                    img = apply_rounded_corners(img, self.radius)
                pm_item = self.scene.addPixmap(pil_to_qpixmap(img))
                pm_item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
                pm_item.setPos(QPointF(rect.x, rect.y))
            self.scene.setSceneRect(QRectF(-20, -20, layout.width + 40, layout.height + 40))

        if self.view.zoom_mode == "fit":
            self._zoom_fit()
        else:
            self.view.resetTransform()
            self.view.scale(self.view.scale_factor, self.view.scale_factor)
            self.lbl_zoom.setText(f"%{int(round(self.view.scale_factor * 100))}")

    def _zoom_fit(self) -> None:
        self.view.zoom_mode = "fit"
        if not self.items:
            return
        self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        sf = self.view.transform().m11()
        self.view.scale_factor = sf
        self.lbl_zoom.setText(f"Sığdır (%{max(1, int(round(sf * 100)))})")

    def _zoom_100(self) -> None:
        self.view.zoom_mode = "manual"
        self.view.resetTransform()
        self.view.scale_factor = 1.0
        self.lbl_zoom.setText("%100")

    def _step_zoom(self, factor: float) -> None:
        self.view.zoom_mode = "manual"
        sf = max(0.03, min(4.0, self.view.scale_factor * factor))
        self.view.resetTransform()
        self.view.scale(sf, sf)
        self.view.scale_factor = sf
        self.lbl_zoom.setText(f"%{int(round(sf * 100))}")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.items and self.view.zoom_mode == "fit":
            self._zoom_fit()

    # ---------- Dışa Aktarma ----------
    def _export_collage(self) -> None:
        if not self.items:
            return
        layout = compute_layout(
            self.items, self.mode, self.grid_cols, self.pack_shape,
            self.align_h, self.align_v, self.gap, self.padding
        )
        ext = "jpg" if self.export_format == "JPEG" else self.export_format.lower()
        default_name = f"kolaj-{layout.width}x{layout.height}.{ext}"
        filt = f"{self.export_format} Dosyası (*.{ext})"
        path, _ = QFileDialog.getSaveFileName(self, "Kolajı Tam Boyut Kaydet", default_name, filt)
        if not path:
            return

        bg_rgba: Optional[Tuple[int, int, int, int]] = None
        if self.bg_mode != "transparent":
            c = QColor(self.bg_mode)
            bg_rgba = (c.red(), c.green(), c.blue(), 255)

        self.btn_export.setEnabled(False)
        self.btn_export.setText("Kaydediliyor...")
        self.status.showMessage(f"1:1 çıktı oluşturuluyor: {layout.width} × {layout.height} px ...")

        self._worker = ExportWorker(path, layout, self.radius, bg_rgba, self.export_format, self.quality)
        self._worker.finished_ok.connect(self._on_export_ok)
        self._worker.failed.connect(self._on_export_failed)
        self._worker.start()

    def _on_export_ok(self, path: str, w: int, h: int, size_mb: float) -> None:
        self.btn_export.setEnabled(True)
        self.btn_export.setText("Tam Boyut İndir / Kaydet")
        msg = f"Kaydedildi: {os.path.basename(path)} ({w}×{h} px, {size_mb:.2f} MB)"
        self.status.showMessage(msg)
        QMessageBox.information(self, "Kolaj Kaydedildi", f"{msg}\n\nKonum:\n{path}")

    def _on_export_failed(self, err: str) -> None:
        self.btn_export.setEnabled(True)
        self.btn_export.setText("Tam Boyut İndir / Kaydet")
        self.status.showMessage("Dışa aktarma hatası.")
        QMessageBox.critical(self, "Kaydetme Hatası", f"Kolaj kaydedilemedi:\n{err}")


def main() -> None:
    app = QApplication(sys.argv)
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    icon_path = os.path.join(base_dir, "kolaj_studyosu.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    app.setStyleSheet(DARK_QSS)
    win = CollageMainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()