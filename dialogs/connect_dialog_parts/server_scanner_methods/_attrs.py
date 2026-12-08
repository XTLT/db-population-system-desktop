from .._imports import *
from .._consts import *
from ..funcs import *



class ServerScannerAttrsMixin:
    # 找到一台服务器就发一次：(地址, 村名)。村名可能为空（证书不匹配或老版本服务端）
    found = pyqtSignal(str, str)
    finished_scan = pyqtSignal()
