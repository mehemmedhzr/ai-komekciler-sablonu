"""
Daxili portalı oxumaq — TEST REJİMİ (ümumi nümunə).

Real rejimdə portal brauzerlə oxunur: Claude daxili brauzerdə səhifəni açır və
texniki/portal/oxu.js skriptini işlədir (yalnız oxuyur). API olmayan portallar üçündür.

Bu proqram eyni nəticəni test səhifəsindən (texniki/test-data/portal/hesabatlar.html)
şəbəkəsiz qurur — köməkçilərin işini real portal olmadan sınamaq üçün.

    python texniki/portal/portal.py test [--gun 10]

Nəticə: {"rejim": "test", "say": N, "qeydler": [{"tarix","isci","bolme","metn","status"}, ...]}
Proqramda şəbəkə, klik, forma göndərmə kodu YOXDUR (test_portal.py yoxlayır).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path

TEXNIKI = Path(__file__).resolve().parent.parent
TEST_SEHIFE = TEXNIKI / "test-data" / "portal" / "hesabatlar.html"
SUTUNLAR = ["tarix", "isci", "bolme", "metn", "status"]   # oxu.js-dəki standartla eyni
HEDD = 300


class _Cedvel(HTMLParser):
    """<tbody> içindəki <tr>/<td> mətnlərini götürür (oxu.js-in 'table tbody tr' seçicisi kimi)."""

    def __init__(self):
        super().__init__()
        self.tbody = self.tr = self.td = False
        self.setirler: list[list[str]] = []
        self._xana: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "tbody":
            self.tbody = True
        elif tag == "tr" and self.tbody:
            self.tr = True
            self.setirler.append([])
        elif tag == "td" and self.tr:
            self.td = True
            self._xana = []

    def handle_endtag(self, tag):
        if tag == "td" and self.td:
            self.td = False
            self.setirler[-1].append(temiz("".join(self._xana)))
        elif tag == "tr":
            self.tr = False
        elif tag == "tbody":
            self.tbody = False

    def handle_data(self, data):
        if self.td:
            self._xana.append(data)


def temiz(s: str) -> str:
    t = re.sub(r"\s+", " ", s or "").strip()
    return t if len(t) <= HEDD else t[:HEDD] + "…"


def cedvel_oxu(html: str) -> list[dict]:
    p = _Cedvel()
    p.feed(html)
    return [{a: (s[i] if i < len(s) else "") for i, a in enumerate(SUTUNLAR)} for s in p.setirler if s]


def _tarix(s: str) -> date | None:
    try:
        return datetime.strptime(s, "%d.%m.%Y").date()
    except ValueError:
        return None


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="portal.py", description="Daxili portal: test rejimi (yalnız oxumaq).")
    alt = ap.add_subparsers(dest="komanda", required=True)
    s = alt.add_parser("test", help="test səhifəsindən oxu")
    s.add_argument("--gun", type=int, default=0, help="yalnız son N günün qeydləri (0 = hamısı)")
    a = ap.parse_args(argv)
    try:
        qeydler = cedvel_oxu(TEST_SEHIFE.read_text(encoding="utf-8"))
    except OSError as e:
        print(json.dumps({"xeta": f"Test səhifəsi oxunmadı: {e}"}, ensure_ascii=False))
        return 1
    if a.gun:
        # test səhifəsinin tarixləri sabitdir; ən son tarixə nisbətən süzülür
        tarixler = [t for t in (_tarix(q["tarix"]) for q in qeydler) if t]
        son = max(tarixler, default=date.today())
        hedd = son - timedelta(days=a.gun)
        qeydler = [q for q in qeydler if (_tarix(q["tarix"]) or son) > hedd]
    print(json.dumps({"rejim": "test", "say": len(qeydler), "qeydler": qeydler}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
