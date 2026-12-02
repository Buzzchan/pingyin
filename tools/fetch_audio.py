"""
下载 63 个基础拼音的读音到 db/audio/（真人录音，来源 du.hanyupinyin.cn，仅供个人学习使用）。
已存在的文件会跳过。文件名 = 拼音（ü 写作 v，整体认读音节不带声调后缀）。

用法（NAS 上，容器已启动）：
    docker compose exec pinyin python tools/fetch_audio.py
或本机（项目目录下）：
    python tools/fetch_audio.py
"""
import os
import urllib.request
from pathlib import Path

BASE_URL = "http://du.hanyupinyin.cn/du/pinyin/"
NAMES = """b p m f d t n l g k h j q x zh ch sh r z c s y w
a o e i u v ai ei ui ao ou iu ie ve er an en in un vn ang eng ing ong
zhi1 chi1 shi1 ri1 zi1 ci1 si1 yi1 wu1 yu1 ye1 yue1 yuan1 yin1 yun1 ying1""".split()
HEADERS = {"Referer": "https://du.hanyupinyin.cn/", "User-Agent": "Mozilla/5.0"}


def target_dir() -> Path:
    db = os.environ.get("DB_PATH")
    root = Path(db).parent if db else Path(__file__).resolve().parent.parent / "db"
    return root / "audio"


def main():
    out = target_dir()
    out.mkdir(parents=True, exist_ok=True)
    ok = 0
    for name in NAMES:
        dst = out / f"{name.rstrip('1')}.mp3"
        if dst.exists() and dst.stat().st_size > 1000:
            ok += 1
            continue
        req = urllib.request.Request(BASE_URL + name + ".mp3", headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as r, open(dst, "wb") as f:
            f.write(r.read())
        ok += 1
    print(f"读音文件就绪：{ok}/{len(NAMES)} → {out}")


if __name__ == "__main__":
    main()
