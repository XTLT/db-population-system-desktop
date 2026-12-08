from .._imports import *
from .._consts import *
from ..funcs import *

ServerScanner = None
get_recent_servers = None
save_recent_server = None

class ConnectDialogSetupUiMixin:
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("连接到服务器")
        title.setFont(QFont(FONT_NAME, 14, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # 自动搜索按钮
        self.btn_scan = QPushButton("🔍 自动搜索局域网服务器")
        self.btn_scan.setFont(QFont(FONT_NAME, FONT_SIZE))
        self.btn_scan.setStyleSheet("""
            QPushButton {
                background-color: #0078D4;
                color: white;
                font-weight: bold;
                padding: 12px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #106EBE;
            }
            QPushButton:disabled {
                background-color: #999;
            }
        """)
        self.btn_scan.clicked.connect(self._start_scan)
        layout.addWidget(self.btn_scan)

        # 扫描状态标签
        self.lbl_status = QLabel("")
        self.lbl_status.setFont(QFont(FONT_NAME, FONT_SIZE))
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("color: #666;")
        self.lbl_status.setVisible(False)
        layout.addWidget(self.lbl_status)

        # 分隔线
        separator = QLabel("─" * 20 + " 或 " + "─" * 20)
        separator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        separator.setStyleSheet("color: #999;")
        layout.addWidget(separator)

        # 手动输入
        self.lbl_input = QLabel("输入服务器地址：")
        self.lbl_input.setFont(QFont(FONT_NAME, FONT_SIZE))
        layout.addWidget(self.lbl_input)

        self.cmb_server = QComboBox()
        self.cmb_server.setEditable(True)
        self.cmb_server.setPlaceholderText("https://服务器IP:端口 或 域名")
        self.cmb_server.setFont(QFont(FONT_NAME, FONT_SIZE))
        
        recent = get_recent_servers()
        if recent:
            self.cmb_server.addItems(recent)
            # 自动填入最近一次成功输入的服务器地址，旧地址保留在下拉历史中
            self.cmb_server.setEditText(recent[0])
        
        layout.addWidget(self.cmb_server)

        # 证书状态 + 导入证书目录（一村一套证书，换村只换证书不重装）
        cert_row = QHBoxLayout()
        cert_row.setSpacing(8)
        self.lbl_cert = QLabel("")
        self.lbl_cert.setFont(QFont(FONT_NAME, FONT_SIZE - 1))
        self.lbl_cert.setStyleSheet("color: #666;")
        cert_row.addWidget(self.lbl_cert, 1)

        self.btn_cert = QPushButton("导入证书…")
        self.btn_cert.setFont(QFont(FONT_NAME, FONT_SIZE - 1))
        self.btn_cert.clicked.connect(self._choose_cert_dir)
        cert_row.addWidget(self.btn_cert)
        layout.addLayout(cert_row)
        self._refresh_cert_status()

        # 按钮区域
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.btn_connect = QPushButton("连接")
        self.btn_connect.setFont(QFont(FONT_NAME, FONT_SIZE))
        self.btn_connect.setStyleSheet(f"background-color: {BTN_SAVE_COLOR}; color: white; font-weight: bold; padding: 10px 30px;")
        self.btn_connect.clicked.connect(self._connect)
        btn_layout.addWidget(self.btn_connect)

        btn_local = QPushButton("本地模式")
        btn_local.setFont(QFont(FONT_NAME, FONT_SIZE))
        btn_local.setStyleSheet(f"background-color: {BTN_CANCEL_COLOR}; padding: 10px 20px;")
        btn_local.clicked.connect(self._local_mode)
        btn_layout.addWidget(btn_local)

        layout.addLayout(btn_layout)

    def _refresh_cert_status(self):
        from ..funcs import get_cert_status

        status = get_cert_status()
        self.lbl_cert.setText(status['text'])
        color = {'ok': '#00875A', 'partial': '#B25E00', 'missing': '#CC0000'}.get(status['state'], '#666')
        self.lbl_cert.setStyleSheet(f"color: {color};")
        self.lbl_cert.setToolTip(status['dir'])

    def _choose_cert_dir(self):
        from PyQt6.QtWidgets import QFileDialog
        from ..funcs import copy_cert_files

        src = QFileDialog.getExistingDirectory(self, "选择该村的证书文件夹（含 server.crt / client.crt / client.key）")
        if not src:
            return

        copied, missing = copy_cert_files(src)
        self._refresh_cert_status()
        if not copied:
            QMessageBox.warning(self, "导入失败", "所选文件夹里没有 .crt / .key 证书文件。")
            return
        if missing:
            QMessageBox.warning(
                self, "证书不完整",
                "已复制：%s\n缺少：%s\n\n缺文件时无法连接服务器，请确认选的是该村的证书文件夹。"
                % ("、".join(copied), "、".join(missing))
            )
        else:
            QMessageBox.information(
                self, "证书已导入",
                "已导入该村证书：%s\n\n客户端会立即用新证书连接，无需重启。" % "、".join(copied)
            )