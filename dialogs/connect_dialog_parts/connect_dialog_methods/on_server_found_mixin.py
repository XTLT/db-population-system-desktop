from .._imports import *
from .._consts import *
from ..funcs import *

ServerScanner = None
get_recent_servers = None
save_recent_server = None

class ConnectDialogOnServerFoundMixin:
    def _on_server_found(self, url, village=''):
        self.server_url = url

        label = f"{village} · {url}" if village else f"未识别村名 · {url}"
        # 同一地址可能已在"最近使用"里（纯地址），复用它并改成带村名的显示，避免重复项
        target = None
        for i in range(self.cmb_server.count()):
            if self.cmb_server.itemData(i) == url or self.cmb_server.itemText(i).strip() == url:
                target = i
                break
        if target is None:
            # 下拉项显示“村名 · 地址”，实际地址存在 itemData 里
            self.cmb_server.addItem(label, url)
        else:
            self.cmb_server.setItemText(target, label)
            self.cmb_server.setItemData(target, url)

        # 输入框只放纯地址，连接时直接可用
        self.cmb_server.setEditText(url)
        self.lbl_status.setText(f"✓ 已找到：{label}")
        self.lbl_status.setStyleSheet("color: green; font-weight: bold;")
        self.lbl_status.setVisible(True)