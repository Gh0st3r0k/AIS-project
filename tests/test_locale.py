from pathlib import Path
import re


def test_translations():
    web = Path(__file__).resolve().parents[1] / "web"
    keys = set()
    for line in (web / "words.txt").read_text(encoding="utf-8").splitlines():
        key, en, sk, ru = line.split("|")
        assert key not in keys
        assert all(text.strip() for text in [en, sk, ru])
        keys.add(key)
    template = "\n".join(f.read_text(encoding="utf-8") for f in web.glob("*.vue"))
    used = set(re.findall(r"""\bt\(["'](\w+)["']\)""", template))
    assert used and not used - keys
