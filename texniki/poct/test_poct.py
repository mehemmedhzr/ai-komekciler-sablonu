"""
Poçt proqramının yoxlanışı. İşə salma:  python texniki/poct/test_poct.py

1) Təhlükəsizlik: proqramın mətnində göndərmə, silmə, köçürmə çağırışı YOXDUR.
2) Yalnız 5 komanda var: yeni, oxu, cavabsiz, teqvim, qaralama.
3) Test rejimində hər komanda işləyir.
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
import poct  # noqa: E402

xetalar = []


def yoxla(serh, sert):
    print(("OK   " if sert else "SƏHV ") + serh)
    if not sert:
        xetalar.append(serh)


# --- 1. Qadağan olunmuş çağırışlar (şərhlər və sənəd mətni nəzərə alınmır)
kod = []
for setir in (BURADA / "poct.py").read_text(encoding="utf-8").splitlines():
    setir = setir.split("#", 1)[0]
    kod.append(setir)
kod = "\n".join(kod)
kod = re.sub(r'"""[\s\S]*?"""', "", kod)          # docstring-lər

QADAGAN = [
    r"\.send\s*\(", r"send_and_save", r"\.delete\s*\(", r"soft_delete", r"move_to_trash",
    r"\.move\s*\(", r"\.copy\s*\(", r"\.archive\s*\(", r"mark_as_junk", r"is_read\s*=",
    r"\.forward\s*\(", r"create_forward", r"\.empty\s*\(", r"\.wipe\s*\(", r"smtplib",
    r"bulk_send", r"bulk_delete", r"bulk_move", r"bulk_archive", r"bulk_update",
]
for q in QADAGAN:
    yoxla(f"qadağan çağırış yoxdur: {q}", re.search(q, kod) is None)

# --- 2. Yalnız 5 komanda
ap = poct.parser_qur()
alt = next(a for a in ap._actions if a.dest == "komanda")
yoxla("yalnız 5 komanda var", set(alt.choices) == {"yeni", "oxu", "cavabsiz", "teqvim", "qaralama"})


# --- 3. Test rejimində işləyir
def isle(*arg):
    b = io.StringIO()
    with redirect_stdout(b):
        kod = poct.main(list(arg))
    return kod, json.loads(b.getvalue())


if poct.ayarlari_oxu().get("POCT_REJIMI", "test") == "test":
    k, n = isle("yeni", "--hamisi")
    yoxla(f"yeni --hamisi işləyir ({n.get('say')} mail)", k == 0 and n["say"] > 0)
    ilk = n["mailler"][0]["id"]
    k, n = isle("oxu", ilk)
    yoxla("oxu işləyir", k == 0 and n["mail"]["metn"])
    k, n = isle("cavabsiz")
    yoxla(f"cavabsiz işləyir ({n.get('say')} mail)", k == 0)
    k, n = isle("teqvim")
    yoxla(f"teqvim işləyir ({len(n.get('gorusler', []))} görüş)", k == 0)
    k, n = isle("qaralama", "--cavab", ilk, "--fayl", "C:/Windows/win.ini")
    yoxla("qovluqdan kənar fayl qəbul edilmir", k == 1)
else:
    print("(EWS rejimi — 3-cü hissə buraxıldı)")

print()
print("NƏTİCƏ:", "hamısı qaydasındadır" if not xetalar else f"{len(xetalar)} səhv")
sys.exit(1 if xetalar else 0)
