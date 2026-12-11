from .._imports import *
from .._consts import *
from ..funcs import *
from network.client import api_search


class HouseBuildEditDialogOnPrefillMixin:
    def _on_prefill(self):
        """从人口库带出：优先按身份证号，没填身份证时按姓名查。

        同名同姓会列出身份证号让人选，避免带错人（2026-12-11）。
        """
        id_card = self.txt_id_card.text().strip().upper()
        name = self.txt_prefill_name.text().strip()
        if not id_card and not name:
            QMessageBox.information(self, "提示", "请输入申请人身份证号，或输入姓名按姓名带出。")
            return
        if not id_card:
            person = self._pick_person_by_name(name)
            if not person:
                return
            id_card = (person.get('id_card') or '').strip().upper()
            if not id_card:
                QMessageBox.information(self, "提示", "该人员在人口库中没有身份证号，请手工填写。")
                return
            self.txt_id_card.setText(id_card)
            if person.get('name'):
                self.e_owner_name.setText(person.get('name'))
        try:
            result = api_house_build_prefill(id_card)
        except Exception as e:
            QMessageBox.warning(self, "提示", f"从人口库带出失败：{e}")
            return
        if not result or not result.get('found'):
            QMessageBox.information(
                self, "提示",
                (result or {}).get('message') or '人口库中没有该身份证号，请手工填写。',
            )
            return

        self.e_owner_name.setText(result.get('owner_name', ''))
        combo_set(self.cmb_gender, result.get('owner_gender', ''))
        self.e_owner_age.setText(result.get('owner_age', ''))
        self.e_owner_phone.setText(result.get('owner_phone', ''))
        self.e_owner_hukou.setText(result.get('owner_hukou', ''))
        self.e_hu_hao.setText(result.get('hu_hao', ''))
        self.e_group_name.setText(result.get('group_name', ''))
        fill_member_rows(self.tbl_members, result.get('members') or [])
        self._show_history_note(result.get('hu_hao', ''), result.get('history') or [])
        self._sync_approval_from_apply()
        QMessageBox.information(
            self, "完成",
            '已从人口库带出：%s，户内成员 %d 人。' % (
                result.get('owner_name', ''), len(result.get('members') or []))
        )

    def _pick_person_by_name(self, name):
        """按姓名查人口库；同名时弹窗列出身份证号让人选。"""
        if not name:
            QMessageBox.information(self, "提示", "请输入姓名。")
            return None
        try:
            rows = api_search(name) or []
        except Exception as e:
            QMessageBox.warning(self, "提示", f"按姓名查询失败：{e}")
            return None
        exact = [r for r in rows if (r.get('name') or '').strip() == name]
        rows = exact or rows
        if not rows:
            QMessageBox.information(self, "提示", "人口库中没有找到该姓名，请检查后重试。")
            return None
        if len(rows) == 1:
            return rows[0]
        return self._choose_person_dialog(name, rows)

    def _choose_person_dialog(self, name, rows):
        dlg = QDialog(self)
        dlg.setWindowTitle("选择人员")
        dlg.resize(720, 380)
        box = QVBoxLayout(dlg)
        tip = QLabel('人口库中有 %d 个“%s”，请按身份证号选择：' % (len(rows), name))
        tip.setFont(QFont(FONT_NAME, FONT_SIZE))
        box.addWidget(tip)

        table = QTableWidget(len(rows), 6)
        table.setHorizontalHeaderLabels(["姓名", "性别", "年龄", "身份证号", "户号", "村组"])
        table.setFont(QFont(FONT_NAME, FONT_SIZE))
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for index, row in enumerate(rows):
            values = [
                row.get('name') or '',
                _gender_from_id_card(row.get('id_card')) or '',
                row.get('age') or '',
                row.get('id_card') or '',
                row.get('hu_hao') or '',
                ' '.join(x for x in ((row.get('group_name') or ''), (row.get('address') or '')) if x),
            ]
            for col, text in enumerate(values):
                table.setItem(index, col, QTableWidgetItem(str(text)))
        table.selectRow(0)
        box.addWidget(table, 1)

        buttons = QHBoxLayout()
        buttons.addStretch()
        btn_ok = QPushButton("确定")
        btn_ok.setStyleSheet(f"background-color: {BTN_SAVE_COLOR}; color: white; padding: 6px 18px;")
        btn_cancel = QPushButton("取消")
        btn_cancel.setStyleSheet(f"background-color: {BTN_CANCEL_COLOR}; padding: 6px 18px;")
        buttons.addWidget(btn_ok)
        buttons.addWidget(btn_cancel)
        box.addLayout(buttons)

        picked = {'row': -1}

        def _ok():
            indexes = table.selectionModel().selectedRows()
            if not indexes:
                QMessageBox.information(dlg, "提示", "请先选择一条人员记录。")
                return
            picked['row'] = indexes[0].row()
            dlg.accept()

        btn_ok.clicked.connect(_ok)
        btn_cancel.clicked.connect(dlg.reject)
        table.doubleClicked.connect(lambda _index: _ok())

        if dlg.exec() != QDialog.DialogCode.Accepted or picked['row'] < 0:
            return None
        return rows[picked['row']]

    def _show_history_note(self, hu_hao, history=None):
        if history:
            parts = []
            for item in history[:3]:
                parts.append('%s（%s，%s ㎡）' % (
                    item.get('app_no', ''),
                    (item.get('created_at') or '')[:10],
                    item.get('apply_land_area', '') or item.get('apply_area_num', ''),
                ))
            text = '该户已有 %d 条建房申请：%s' % (len(history), '；'.join(parts))
            if len(history) > 3:
                text += ' 等'
        elif hu_hao:
            text = '当前记录所属户号：%s（一户可多次申请，历史记录会保留）' % hu_hao
        else:
            text = ''
        self.lbl_history.setText(text)


def _gender_from_id_card(id_card):
    """身份证第 17 位奇数为男、偶数为女。"""
    text = (id_card or '').strip()
    if len(text) != 18 or not text[16].isdigit():
        return ''
    return '男' if int(text[16]) % 2 else '女'