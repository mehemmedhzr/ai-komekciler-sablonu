"""
Redmine proqramının yoxlanışı. İşə salma:  python texniki/redmine/test_redmine.py

1) Təhlükəsizlik: proqramda POST, PUT, PATCH, DELETE və ya məlumat göndərən kod YOXDUR.
2) Yalnız 4 komanda var: aciq, gecikenler, yaxinlasanlar, tapsiriq.
3) Test rejimində hər komanda işləyir və nəticələr düzgündür.
"""

import io
import json
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))
import redmine as rd  # noqa: E402

xetalar = []


def yoxla(serh, sert):
    print(("OK   " if sert else "SƏHV ") + serh)
    if not sert:
        xetalar.append(serh)


# --- 1. Yalnız GET (şərhlər və docstring-lər nəzərə alınmır)
kod = "\n".join(s.split("#", 1)[0] for s in (BURADA / "redmine.py").read_text(encoding="utf-8").splitlines())
kod = re.sub(r'"""[\s\S]*?"""', "", kod)

for metod in ("POST", "PUT", "PATCH", "DELETE"):
    yoxla(f"{metod} yoxdur", re.search(rf"\b{metod}\b", kod, re.I) is None)
for q in (r"\bmethod\s*=", r"\bdata\s*=", r"\bjson\s*=", r"\.post\s*\(", r"\.put\s*\(", r"\.patch\s*\(",
          r"\.delete\s*\(", r"\brequests\b", r"http\.client", r"\.request\s*\(", r"add_data", r"\.data\s*="):
    yoxla(f"qadağan kod yoxdur: {q}", re.search(q, kod) is None)
yoxla("şəbəkəyə yalnız bir yerdən müraciət (urlopen)", len(re.findall(r"urlopen\s*\(", kod)) == 1)
yoxla("Request yalnız bir yerdə", len(re.findall(r"Request\s*\(", kod)) == 1)

# --- 2. Yalnız 4 komanda
alt = next(a for a in rd.parser_qur()._actions if a.dest == "komanda")
yoxla("yalnız 4 komanda var", set(alt.choices) == {"aciq", "gecikenler", "yaxinlasanlar", "tapsiriq"})


# --- 3. Test rejimi
def isle(*arg):
    b = io.StringIO()
    with redirect_stdout(b):
        k = rd.main(["--rejim", "test", *arg])
    return k, json.loads(b.getvalue())


k, n = isle("aciq")
idler = {t["id"] for t in n["tapsiriqlar"]}
yoxla(f"aciq işləyir ({n['say']})", k == 0 and n["say"] == 8)
yoxla("Resolved və Closed aktiv sayılmır", not idler & {9109, 9110})
k, n = isle("aciq", "--kim", "men")
yoxla(f"--kim men ({n['say']})", k == 0 and {t["id"] for t in n["tapsiriqlar"]} == {9104, 9105, 9106})
k, n = isle("aciq", "--kim", "verdiyim")
yoxla(f"--kim verdiyim ({n['say']})", k == 0 and n["say"] == 5)
yoxla("verdiyim: Resolved 'yoxlamanı gözləyən'də", [t["id"] for t in n["yoxlamani_gozleyen"]] == [9109])
k, n = isle("aciq", "--kim", "men")
yoxla("men: 'yoxlamanı gözləyən' yoxdur", "yoxlamani_gozleyen" not in n)
k, n = isle("gecikenler")
yoxla(f"gecikenler ({n['say']})", k == 0 and {t["id"] for t in n["tapsiriqlar"]} == {9103, 9106})
k, n = isle("yaxinlasanlar")
yoxla(f"yaxinlasanlar ({n['say']})", k == 0 and {t["id"] for t in n["tapsiriqlar"]} == {9101, 9102, 9104})
k, n = isle("tapsiriq", "9101")
yoxla("tapsiriq işləyir", k == 0 and n["tapsiriq"]["son_serhler"])
k, n = isle("aciq", "--yalniz-say")
yoxla("--yalniz-say məzmun göstərmir", k == 0 and "tapsiriqlar" not in n and n["sahe_adlari"])
k, n = isle("tapsiriq", "1")
yoxla("olmayan tapşırıq xəta verir", k == 1)

print()
print("NƏTİCƏ:", "hamısı qaydasındadır" if not xetalar else f"{len(xetalar)} səhv")
sys.exit(1 if xetalar else 0)
