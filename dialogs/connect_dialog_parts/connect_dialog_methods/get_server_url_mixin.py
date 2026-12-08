from .._imports import *
from .._consts import *
from ..funcs import *

ServerScanner = None
get_recent_servers = None
save_recent_server = None

class ConnectDialogGetServerUrlMixin:
    def get_server_url(self) -> str:
        text = self.cmb_server.currentText().strip()
        # 下拉项是“村名 · 地址”，真实地址存在 itemData；手输的地址没有 itemData
        idx = self.cmb_server.findText(text)
        if idx >= 0:
            data = self.cmb_server.itemData(idx)
            if data:
                return str(data).strip()
        return text