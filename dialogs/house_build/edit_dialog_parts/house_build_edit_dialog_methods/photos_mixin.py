"""证件材料页：导入身份证正反面、户口簿各页，导出 PDF 时附在资料最后。

照片跟申请表一起保存（payload 里的 photos），入库时由服务端统一转正、压缩。
"""

import base64
import os

from .._imports import *
from .._consts import *
from ..funcs import *

MAX_EDGE = 1600
JPEG_QUALITY = 82
PHOTO_HINT = ("身份证正面、反面各一张（导出时同一页，正面在前）；"
              "户口簿可多张，导出时一页两张。照片保存后才会写进服务器。")

KIND_LABELS = {'id_front': '身份证正面', 'id_back': '身份证反面', 'household': '户口簿'}
IMAGE_FILTER = "图片文件 (*.jpg *.jpeg *.png *.bmp);;所有文件 (*.*)"


def encode_image_file(path, max_edge=MAX_EDGE, quality=JPEG_QUALITY):
    """把本地图片读成最长边受限的 JPEG base64，控制入库体积。"""
    image = QImage(path)
    if image.isNull():
        raise ValueError('无法读取图片：%s' % os.path.basename(path))
    if image.width() > max_edge or image.height() > max_edge:
        image = image.scaled(
            max_edge, max_edge,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, 'JPEG', quality)
    data = bytes(buffer.data())
    buffer.close()
    return base64.b64encode(data).decode('ascii')


class HouseBuildEditDialogPhotosMixin:
    def _setup_photos_tab(self):
        outer = QVBoxLayout(self.tab_photos)
        outer.setContentsMargins(6, 6, 6, 6)

        hint = QLabel(PHOTO_HINT)
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #666666;")
        hint.setFont(QFont(FONT_NAME, FONT_SIZE))
        outer.addWidget(hint)

        self.lst_photos = QListWidget()
        self.lst_photos.setViewMode(QListWidget.ViewMode.IconMode)
        self.lst_photos.setIconSize(QSize(150, 110))
        self.lst_photos.setGridSize(QSize(160, 170))
        self.lst_photos.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.lst_photos.setMovement(QListWidget.Movement.Static)
        self.lst_photos.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.lst_photos.setFont(QFont(FONT_NAME, FONT_SIZE))
        self.lst_photos.itemDoubleClicked.connect(lambda _item: self._preview_photo())
        outer.addWidget(self.lst_photos, 1)

        row = QHBoxLayout()
        btn_front = QPushButton("身份证正面")
        btn_back = QPushButton("身份证反面")
        btn_hh = QPushButton("户口簿（可多选）")
        btn_preview = QPushButton("预览")
        btn_delete = QPushButton("删除选中")
        for btn in (btn_front, btn_back, btn_hh, btn_preview, btn_delete):
            btn.setStyleSheet("padding: 6px 10px;")
            btn.setFont(QFont(FONT_NAME, FONT_SIZE))
            row.addWidget(btn)
        row.addStretch()
        outer.addLayout(row)

        btn_front.clicked.connect(lambda: self._add_photos('id_front'))
        btn_back.clicked.connect(lambda: self._add_photos('id_back'))
        btn_hh.clicked.connect(lambda: self._add_photos('household'))
        btn_preview.clicked.connect(self._preview_photo)
        btn_delete.clicked.connect(self._delete_photo)

        self.photos = []

    # ---------- 数据 ----------
    def _load_photos(self, data):
        self.photos = []
        for item in (data or {}).get('photos') or []:
            kind = (item or {}).get('kind') or ''
            if kind not in KIND_LABELS or not item.get('data'):
                continue
            self.photos.append({
                'id': str(item.get('id') or ''),
                'kind': kind,
                'seq': str(item.get('seq') or ''),
                'data': item.get('data') or '',
            })
        self._sort_photos()
        self._refresh_photos()

    def _collect_photos(self):
        """已入库的照片只传 id，由服务端沿用原图；新照片才带 base64。"""
        items = []
        for p in getattr(self, 'photos', []):
            item = {'id': p.get('id') or '', 'kind': p['kind'], 'seq': p.get('seq') or ''}
            if not item['id']:
                item['data'] = p.get('data') or ''
            items.append(item)
        return items

    def _sort_photos(self):
        order = {'id_front': 0, 'id_back': 1, 'household': 2}
        self.photos.sort(key=lambda p: order.get(p['kind'], 9))

    # ---------- 界面 ----------
    def _refresh_photos(self):
        self.lst_photos.clear()
        counts = {'household': 0}
        for index, photo in enumerate(self.photos):
            if photo['kind'] == 'household':
                counts['household'] += 1
                label = '户口簿第%d页' % counts['household']
            else:
                label = KIND_LABELS[photo['kind']]
            item = QListWidgetItem(self._photo_icon(photo), label)
            item.setData(Qt.ItemDataRole.UserRole, index)
            self.lst_photos.addItem(item)

    def _photo_icon(self, photo):
        pixmap = QPixmap()
        try:
            pixmap.loadFromData(base64.b64decode(photo.get('data') or ''))
        except Exception:
            return QIcon()
        if pixmap.isNull():
            return QIcon()
        return QIcon(pixmap.scaled(
            150, 110,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))

    def _add_photos(self, kind):
        paths, _ = QFileDialog.getOpenFileNames(self, '选择%s照片' % KIND_LABELS[kind], '', IMAGE_FILTER)
        if not paths:
            return
        if kind in ('id_front', 'id_back'):
            paths = paths[:1]
            self.photos = [p for p in self.photos if p['kind'] != kind]
        added = 0
        for path in paths:
            try:
                data = encode_image_file(path)
            except Exception as e:
                QMessageBox.warning(self, '提示', str(e))
                continue
            self.photos.append({'id': '', 'kind': kind, 'seq': '', 'data': data})
            added += 1
        if added:
            self._sort_photos()
            self._refresh_photos()

    def _current_photo(self):
        item = self.lst_photos.currentItem()
        if item is None:
            return None
        index = item.data(Qt.ItemDataRole.UserRole)
        if index is None or index >= len(self.photos):
            return None
        return self.photos[index]

    def _delete_photo(self):
        photo = self._current_photo()
        if photo is None:
            QMessageBox.information(self, '提示', '请先在列表里选中要删除的照片。')
            return
        self.photos.remove(photo)
        self._refresh_photos()

    def _preview_photo(self):
        photo = self._current_photo()
        if photo is None:
            QMessageBox.information(self, '提示', '请先在列表里选中要查看的照片。')
            return
        pixmap = QPixmap()
        pixmap.loadFromData(base64.b64decode(photo.get('data') or ''))
        if pixmap.isNull():
            QMessageBox.warning(self, '提示', '这张照片读取失败，请重新导入。')
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(KIND_LABELS.get(photo['kind'], '照片'))
        layout = QVBoxLayout(dialog)
        label = QLabel()
        label.setPixmap(pixmap.scaled(
            820, 620,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))
        layout.addWidget(label)
        dialog.resize(label.pixmap().size())
        dialog.exec()