"""Shared I/O for the public Surge rule lists."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules"
BASE = "https://raw.githubusercontent.com/FunyimsZhao/surge-rules/main/"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("官方地址发生重定向，请人工核实数据源")


def read_source(url, local, limit):
    if local:
        stream = local.open("rb")
    else:
        if not url.startswith("https://"):
            raise ValueError("只允许通过 HTTPS 下载")
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; surge-rules-updater/1.0)"})
        stream = build_opener(NoRedirect).open(request, timeout=60)
    with stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("输入超出体积上限")
    return raw


def save_or_check(path, content, check):
    if path.resolve() != path:
        raise ValueError(f"不接受符号链接 {path.name}")
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return
    if check:
        raise SystemExit(f"需更新 {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                            delete=False) as staged:
        staged.write(content)
    stage = Path(staged.name)
    stage.chmod(0o644)
    stage.replace(path)
