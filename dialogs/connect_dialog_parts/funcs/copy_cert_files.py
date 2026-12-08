"""把某个村提供的证书文件复制到本机 certs 目录。

一村一套部署后，每村一套证书（server.crt / client.crt / client.key）。
换村时只需要换这个目录里的三个文件，不用重装客户端。
"""
from .._imports import *
from .._consts import *

_CERT_EXTS = ('.crt', '.key', '.pem')
_NEEDED = ('server.crt', 'client.crt', 'client.key')


def copy_cert_files(src_dir):
    """返回 (copied_names, missing_names)。"""
    import shutil

    from core.config import CERT_DIR

    if not src_dir or not os.path.isdir(src_dir):
        return [], list(_NEEDED)

    os.makedirs(CERT_DIR, exist_ok=True)
    copied = []
    for name in os.listdir(src_dir):
        if not name.lower().endswith(_CERT_EXTS):
            continue
        src = os.path.join(src_dir, name)
        if not os.path.isfile(src):
            continue
        shutil.copy2(src, os.path.join(CERT_DIR, name))
        copied.append(name)

    missing = [n for n in _NEEDED if not os.path.exists(os.path.join(CERT_DIR, n))]
    return copied, missing