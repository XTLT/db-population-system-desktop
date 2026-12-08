from .._imports import *
from .._consts import *

# 扫描时每个 IP 的 TCP 探测超时（秒）：LAN 内 0.35s 足够，失败就当没这台机器
_TCP_TIMEOUT = 0.35
# 并发线程数：254 个地址在几百毫秒内探完，避免原来串行 254×0.15s≈38s 的等待
_MAX_WORKERS = 48
# 服务器默认端口（服务端 install.sh 的 -p 默认值）
_SERVER_PORT = 5000


class ServerScannerRunMixin:
    def run(self):
        import concurrent.futures
        import socket

        # 运行时再导入：本模块在包初始化早期被加载，顶层 star import 拿不到 funcs 的新函数
        from ..funcs import fetch_instance_info

        def local_ipv4():
            """本机所有 IPv4 地址：多网卡（有线/无线/虚拟网卡）时不能只看默认路由那一个。"""
            ips = set()
            try:
                for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
                    ips.add(info[4][0])
            except Exception:
                pass
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                ips.add(s.getsockname()[0])
                s.close()
            except Exception:
                pass
            return {ip for ip in ips
                    if not ip.startswith('127.') and not ip.startswith('169.254.')}

        seen = set()
        results = []

        def probe(ip):
            """返回 (url, 村名) 或 None。端口开着就算找到，村名取不到时为空。"""
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(_TCP_TIMEOUT)
                opened = sock.connect_ex((ip, _SERVER_PORT)) == 0
                sock.close()
            except Exception:
                return None
            if not opened:
                return None

            url = f"https://{ip}:{_SERVER_PORT}"
            # 用本机 certs 里的证书取村名：证书对得上才能读到，对不上说明是别的村
            info = fetch_instance_info(url, timeout=2.5)
            if info is not None:
                return (url, info.get('display_name') or info.get('village_name') or '')
            return (url, '')

        targets = ['127.0.0.1']
        for ip in local_ipv4():
            base = ".".join(ip.split(".")[:3])
            targets += [f"{base}.{i}" for i in range(1, 255)
                        if f"{base}.{i}" != ip and f"{base}.{i}" not in targets]
        targets = list(dict.fromkeys(targets))

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=_MAX_WORKERS) as pool:
                futures = {pool.submit(probe, ip): ip for ip in targets}
                for fut in concurrent.futures.as_completed(futures):
                    try:
                        item = fut.result()
                    except Exception:
                        continue
                    if not item:
                        continue
                    url, village = item
                    key = url.replace('127.0.0.1', 'localhost')
                    if key in seen:
                        continue
                    seen.add(key)
                    results.append(item)
                    self.found.emit(url, village)
        finally:
            self.finished_scan.emit()