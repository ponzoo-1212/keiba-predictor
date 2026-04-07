import os
import json
import hashlib
import time
from config import CACHE_DIR

EXPIRE_SECONDS = 6 * 3600  # 6時間キャッシュ


def _path(url: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    key = hashlib.md5(url.encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{key}.json")


def get(url: str) -> str | None:
    p = _path(url)
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        data = json.load(f)
    if time.time() - data['ts'] > EXPIRE_SECONDS:
        return None
    return data['html']


def set(url: str, html: str) -> None:
    p = _path(url)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({'ts': time.time(), 'html': html}, f, ensure_ascii=False)
