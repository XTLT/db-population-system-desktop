from .._imports import *
from .._consts import *
from ..funcs import *


class HouseBuildEditDialogSaveMixin:
    def _meeting_missing_items(self):
        """会议记录结论里还没选的项，用于保存前提醒补选。"""
        pairs = (
            (self.cmb_meeting_truthful, "申请情况是否属实"),
            (self.cmb_meeting_qualified, "是否符合条件及要求"),
            (self.cmb_meeting_dispute, "相邻权利人是否有异议"),
            (self.cmb_meeting_approve, "会议是否通过"),
        )
        missing = [label for combo, label in pairs if not combo.currentData()]
        if (self.cmb_meeting_dispute.currentData() == "有"
                and not self.cmb_meeting_dispute_valid.currentData()):
            missing.append("异议是否成立")
        return missing

    def _confirm_meeting_missing(self, missing):
        """返回 True 表示仍然保存，False 表示回表单补选。"""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("提示")
        box.setText("会议记录结论还有 %d 项没有选择：" % len(missing))
        box.setInformativeText("%s\n\n建议先补选。未选的项导出的 PDF 会打印 □ 留手填；"
                               "多户共用一张会议记录时，各户选择不一致会按户分别成文。"
                               % "、".join(missing))
        btn_back = box.addButton("返回补选", QMessageBox.ButtonRole.RejectRole)
        box.addButton("仍要保存", QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(btn_back)
        box.exec()
        return box.clickedButton() is not btn_back

    def _save(self):
        payload = self._collect_data()
        if payload is None:
            return
        missing = self._meeting_missing_items()
        if missing and not self._confirm_meeting_missing(missing):
            return
        try:
            if self.app_id:
                result = api_house_build_update(self.app_id, payload)
            else:
                result = api_house_build_create(payload)
        except Exception as e:
            QMessageBox.warning(self, "提示", f"保存失败：{e}")
            return

        saved = (result or {}).get('data') or result or {}
        new_id = saved.get('id') or self.app_id
        if new_id:
            self.app_id = new_id
        # 用服务端返回的照片（含新生成的 id）刷新，下次保存就不用重传 base64
        if isinstance(saved.get('photos'), list):
            self._load_photos(saved)
        self.txt_app_no.setText(saved.get('app_no', self.txt_app_no.text()))
        QMessageBox.information(
            self, "完成",
            '已保存。申请编号：%s' % (saved.get('app_no') or self.txt_app_no.text() or ''),
        )
        self.accept()
