from .._imports import *
from .._consts import *
from ..funcs import *

ServerScanner = None
get_recent_servers = None
save_recent_server = None

class ConnectDialogConnectMixin:
    def _connect(self):
        # 运行时导入：本模块在包初始化早期加载，顶层 star import 拿不到 funcs 的新函数
        from ..funcs import (
            fetch_instance_info, get_cert_status,
            get_last_village, save_last_village,
        )

        url = self.get_server_url()
        if not url:
            QMessageBox.warning(self, "提示", "请输入服务器地址！")
            return

        # 一村一套部署：连之前先确认对面是哪个村，避免把别的村数据当本村
        info = fetch_instance_info(url)
        if info is None:
            cert = get_cert_status()
            if cert['state'] != 'ok':
                QMessageBox.warning(
                    self, "无法识别服务器",
                    "读不到服务器身份，可能是证书还没导入或不匹配。\n\n"
                    f"当前证书状态：{cert['text']}\n证书目录：{cert['dir']}\n\n"
                    "请点“导入证书…”选择本村的证书文件夹后再连接。"
                )
                return
            # 证书齐全但仍取不到身份：多半是老版本服务端，允许继续
        else:
            last = get_last_village()
            last_code = (last.get('village_code') or '').strip()
            last_name = (last.get('display_name') or '').strip()
            cur_code = (info.get('village_code') or '').strip()
            cur_name = (info.get('display_name') or '').strip()

            if last_code and cur_code and last_code != cur_code:
                reply = QMessageBox.question(
                    self, "确认连接哪个村",
                    f"上次连接的是：{last_name or last_code}\n"
                    f"这次要连的是：{cur_name or cur_code}\n\n"
                    "两个村的数据是分开的，确认要切换到另一个村吗？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return

            save_last_village(url, info)
            if cur_name:
                self.lbl_status.setVisible(True)
                self.lbl_status.setText(f"✓ 正在连接：{cur_name}")
                self.lbl_status.setStyleSheet("color: green; font-weight: bold;")

        save_recent_server(url)
        self.accept()