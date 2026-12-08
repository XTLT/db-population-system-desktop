from .._imports import *
from .._consts import *
from ..funcs import *

ServerScanner = None
get_recent_servers = None
save_recent_server = None

class ConnectDialogOnScanFinishedMixin:
    def _on_scan_finished(self):
        if not self.server_url:
            self.lbl_status.setText("未找到局域网服务器，请手动输入地址")
            self.lbl_status.setStyleSheet("color: #CC0000;")
        else:
            count = self.cmb_server.count()
            if count > 1:
                # 同一局域网里可能有多套服务（多村各一套），列出村名供选择
                self.lbl_status.setText(f"找到 {count} 台服务器，请在下方下拉框选择本村的服务器")
                self.lbl_status.setStyleSheet("color: #0078D4; font-weight: bold;")
        self.btn_scan.setEnabled(True)
        self.btn_scan.setText("🔍 自动搜索局域网服务器")