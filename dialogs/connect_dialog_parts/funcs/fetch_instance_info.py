"""请求服务器 /api/instance，取回"这是哪个村"。

服务端 5000 端口由 gunicorn 直接终结 mTLS，必须带客户端证书才能握手，
所以这里用本机 certs 目录下的证书发起请求。

校验方式与移动端一致：按证书指纹钉扎（比对对端证书 DER 的 SHA-256），
不走 CA 链校验 —— 现场证书是自签的，链校验会被 OpenSSL 3 以
"CA cert does not include key usage extension" 直接判失败。
"""
from .._imports import *
from .._consts import *


def _certs_dir():
    from core.config import CERT_DIR
    return CERT_DIR


def _pem_to_der_sha256(pem_bytes):
    """PEM 证书转 DER 后算 SHA-256 十六进制摘要。"""
    import base64
    import hashlib

    text = pem_bytes.decode('utf-8', 'ignore')
    b64 = ''.join(
        line.strip() for line in text.splitlines()
        if line.strip() and not line.startswith('-----')
    )
    return hashlib.sha256(base64.b64decode(b64)).hexdigest()


def fetch_instance_info(url, timeout=3.0):
    """返回 {'village_name','town_name','village_code','display_name','named'}；失败返回 None。"""
    import hashlib
    import http.client
    import json
    import os
    import ssl
    from urllib.parse import urlsplit

    base = (url or '').strip().rstrip('/')
    if not base:
        return None
    if not base.startswith(('http://', 'https://')):
        base = 'https://' + base

    parts = urlsplit(base)
    host = parts.hostname
    if not host:
        return None
    is_https = parts.scheme != 'http'
    port = parts.port or (443 if is_https else 80)
    path = (parts.path or '') + '/api/instance'

    certs = _certs_dir()
    server_crt = os.path.join(certs, 'server.crt')
    client_crt = os.path.join(certs, 'client.crt')
    client_key = os.path.join(certs, 'client.key')

    # 期望的对端证书指纹（有 server.crt 才做固定校验）
    expected = None
    if is_https and os.path.exists(server_crt):
        try:
            with open(server_crt, 'rb') as f:
                expected = _pem_to_der_sha256(f.read())
        except Exception:
            expected = None

    conn = None
    try:
        if is_https:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE  # 改用手工指纹校验，见下
            if os.path.exists(client_crt) and os.path.exists(client_key):
                ctx.load_cert_chain(client_crt, client_key)
            conn = http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx)
            conn.connect()
            der = conn.sock.getpeercert(binary_form=True)
            if expected is not None:
                actual = hashlib.sha256(der).hexdigest() if der else ''
                if actual != expected:
                    return None
        else:
            conn = http.client.HTTPConnection(host, port, timeout=timeout)
            conn.connect()

        conn.request('GET', path, headers={'User-Agent': 'population-desktop'})
        resp = conn.getresponse()
        if resp.status != 200:
            return None
        payload = json.loads(resp.read().decode('utf-8'))
    except Exception:
        return None
    finally:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass

    inst = payload.get('instance') or {}
    name = (inst.get('village_name') or '').strip()
    town = (inst.get('town_name') or '').strip()
    code = (inst.get('village_code') or '').strip()
    display = (inst.get('display_name') or '').strip() or name or town
    return {
        'village_name': name,
        'town_name': town,
        'village_code': code,
        'display_name': display,
        'named': bool(inst.get('named')),
    }