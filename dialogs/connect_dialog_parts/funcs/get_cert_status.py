"""本机证书目录状态：客户端连服务器时的证书在 <安装目录>/certs 下。"""
from .._imports import *
from .._consts import *


def get_cert_status():
    from core.config import CERT_DIR

    certs = CERT_DIR
    server_crt = os.path.join(certs, 'server.crt')
    client_crt = os.path.join(certs, 'client.crt')
    client_key = os.path.join(certs, 'client.key')

    has_server = os.path.exists(server_crt)
    has_client = os.path.exists(client_crt) and os.path.exists(client_key)
    if has_server and has_client:
        state = 'ok'
        text = '证书已配置'
    elif has_server or has_client:
        state = 'partial'
        text = '证书不完整（缺客户端证书或服务器证书）'
    else:
        state = 'missing'
        text = '未导入证书（无法连接已启用 mTLS 的服务器）'

    return {
        'dir': certs,
        'has_server_crt': has_server,
        'has_client_cert': has_client,
        'state': state,
        'text': text,
    }