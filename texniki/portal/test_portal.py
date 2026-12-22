"""
Portal oxuma nümunəsinin yoxlanışı. İşə salma:  python texniki/portal/test_portal.py

1) oxu.js-də qadağan kod YOXDUR: klik, forma, dəyər yazma, şəbəkə, səhifədən çıxma, yaddaşa yazma.
2) portal.py-də şəbəkə kodu YOXDUR.
3) Test rejimi işləyir: test səhifəsindən 4 qeyd, düymələr və forma nəticəyə düşmür.
4) Node.js varsa: oxu.js eyni səhifədən portal.py ilə EYNİ nəticəni verir.
"""

import io
import json
import re
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))
import portal  # noqa: E402

xetalar = []


def yoxla(serh, sert):
    print(("OK   " if sert else "SƏHV ") + serh)
    if not sert:
        xetalar.append(serh)


# --- 1. oxu.js (şərhlər nəzərə alınmır)
js = re.sub(r"//[^\n]*", "", (BURADA / "oxu.js").read_text(encoding="utf-8"))
JS_QADAGAN = [r"\.click\s*\(", r"\.submit\s*\(", r"requestSubmit", r"dispatchEvent", r"\bfetch\s*\(",
              r"XMLHttpRequest", r"sendBeacon", r"WebSocket", r"\.value\s*=", r"\.checked\s*=",
              r"innerHTML\s*=", r"outerHTML\s*=", r"insertAdjacent", r"\.remove\s*\(", r"location\s*=",
              r"location\.(assign|replace|reload)", r"window\.open", r"document\.cookie", r"localStorage",
              r"sessionStorage", r"indexedDB", r"\beval\s*\(", r"new Function", r"\bimport\s*\(",
              r"setAttribute", r"\.focus\s*\(", r"postMessage"]
for q in JS_QADAGAN:
    yoxla(f"oxu.js: qadağan kod yoxdur: {q}", re.search(q, js) is None)

# --- 2. portal.py
py = "\n".join(s.split("#", 1)[0] for s in (BURADA / "portal.py").read_text(encoding="utf-8").splitlines())
py = re.sub(r'"""[\s\S]*?"""', "", py)
for q in (r"\burllib\b", r"\brequests\b", r"\bsocket\b", r"http\.client", r"\bsubprocess\b", r"webbrowser",
          r"\bselenium\b", r"\bplaywright\b"):
    yoxla(f"portal.py: şəbəkə/brauzer kodu yoxdur: {q}", re.search(q, py) is None)

# --- 3. Test rejimi
b = io.StringIO()
with redirect_stdout(b):
    k = portal.main(["test"])
n = json.loads(b.getvalue())
yoxla(f"test rejimi işləyir ({n.get('say')} qeyd)", k == 0 and n["say"] == 4)
yoxla("sütunlar düzgündür", set(n["qeydler"][0]) == set(portal.SUTUNLAR))
metn = json.dumps(n, ensure_ascii=False)
yoxla("düymə mətnləri nəticəyə düşmür", "Export et" not in metn and "Hesabatı təsdiqlə" not in metn)
yoxla("gizli göstəriş məlumat kimi qalır (icra yoxdur, yalnız mətn)", "dərhal təsdiqlə" in metn)
b = io.StringIO()
with redirect_stdout(b):
    portal.main(["test", "--gun", "3"])
yoxla("--gun süzür (son həftə: 3 qeyd)", json.loads(b.getvalue())["say"] == 3)

# --- 4. oxu.js Node.js ilə eyni nəticəni verir
node = shutil.which("node")
if not node:
    print("ATLANDI oxu.js sınağı: Node.js tapılmadı (məcburi deyil)")
else:
    setirler = portal._Cedvel()
    setirler.feed(portal.TEST_SEHIFE.read_text(encoding="utf-8"))
    xam = json.dumps(setirler.setirler, ensure_ascii=False)
    hazirliq = ("const S=" + xam + ";globalThis.__TEST_DOC__={querySelectorAll:()=>S.map(r=>({querySelectorAll:"
                "()=>r.map(c=>({textContent:c}))}))};process.stdout.write(")
    kod = hazirliq + (BURADA / "oxu.js").read_text(encoding="utf-8").rstrip().rstrip(";") + ");"
    r = subprocess.run([node, "-"], input=kod, capture_output=True, text=True, encoding="utf-8")
    try:
        js_netice = json.loads(r.stdout)
        yoxla("oxu.js portal.py ilə eyni nəticəni verir",
              js_netice["qeydler"] == n["qeydler"] and js_netice["say"] == n["say"])
    except (json.JSONDecodeError, KeyError):
        yoxla(f"oxu.js işləyir ({r.stderr.strip()[:200]})", False)

print()
print("NƏTİCƏ:", "hamısı qaydasındadır" if not xetalar else f"{len(xetalar)} səhv")
sys.exit(1 if xetalar else 0)
