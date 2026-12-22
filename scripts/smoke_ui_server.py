import re
import sys
import urllib.request

sys.path.insert(0, "src")
import avatar_ui as a

root = a._resolve_ui_root()
print("root:", root)
assert root is not None
server, url = a._start_ui_server(root)
try:
    html = urllib.request.urlopen(url).read().decode("utf-8")
    print("index bytes:", len(html))
    assets = re.findall(r'/_next/static/[^" ]+\.js', html)
    print("first asset:", assets[0] if assets else None)
    assert assets
    response = urllib.request.urlopen(url.rstrip("/") + assets[0])
    body = response.read()
    print("asset status:", response.status)
    print("asset ctype:", response.headers.get("Content-Type"))
    print("asset bytes:", len(body))
    assert "text/javascript" in (response.headers.get("Content-Type") or "")
finally:
    server.shutdown()
    server.server_close()
print("UI SERVER OK")
