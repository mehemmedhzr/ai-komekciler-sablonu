"""
adlar.py yoxlaması:  python texniki/test_adlar.py

1. Uydurma reyestrlə (git-də) — yazılış formaları, transliterasiya, eyni adlı iki nəfər,
   ata adı, tanınmayan ad, mail və Redmine id üstünlüyü, şöbə strukturu, qadağan modullar.
2. Əgər bilik/adlar-testleri.md varsa (git-ə düşmür) — real reyestrlə (bilik/insanlar.md) həmin hallar.
   Format:  - <giriş> => <gözlənilən düzgün ad | TANINMADI>
            giriş "mail:<ünvan>" və ya "redmine:<id>" də ola bilər.
"""

from __future__ import annotations

import ast
import re
import sys
import tempfile
from pathlib import Path

TEXNIKI = Path(__file__).resolve().parent
KOK = TEXNIKI.parent
sys.path.insert(0, str(TEXNIKI))
import adlar  # noqa: E402

UYDURMA = """# Şəxslər reyestri (sınaq)

## Şöbələr

| Şöbə | Qısa ad | Müdir | Hesabat necə gəlir | Hesabat vaxtı | Redmine strukturu |
| --- | --- | --- | --- | --- | --- |
| Data şöbəsi | Data | Kamal Sınaqov | mail | cümə 16:00 | [DOLDURULACAQ] |
| Proqram təminatı şöbəsi | PTŞ | — | portal | — | Proqram təminatı şöbəsi |

## Şəxslər

| Ad (düzgün yazılış) | Rol | Şöbə | Mail | Portalda görünüşü | Redmine-da görünüşü | Redmine id | Ad variantları |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rüstəm Nümunəzadə | Rəhbər | — | rustem.numunezade@numune.test | [DOLDURULACAQ] | Rustam Numunazada | 1 | |
| Kamal Sınaqov | Şöbə müdiri | Data | kamal.sinaqov@numune.test | | Kamal Sinaqov | 11 | |
| Kamal Çağırlı | İşçi | PTŞ | kamal.chaghirli@numune.test | ÇAĞIRLI KAMAL RAUF OĞLU | Kamal Chaghirli | 12 | |
| Sənan Həsənxanlı | İşçi | PTŞ | sanan.hasankhanli@numune.test | | Sanan Hasankhanli | 14 | |
| Cəmilə Xəlilova | İşçi | PTŞ | jamila.khalilova@numune.test | | | 15 | Jamila Khalilova |
| Şəhla Qasımlı | İşçi | PTŞ | shahla.gasimli@numune.test | | | 16 | Shahla Gasimli |
| Rəşad Nümunəli | İşçi | PTŞ | [DOLDURULACAQ] | | | | |
"""

XETALAR: list[str] = []


def yoxla(serh: str, sert: bool):
    print(("  ok   " if sert else "  SƏHV ") + serh)
    if not sert:
        XETALAR.append(serh)


def ad_of(r, giris, **k):
    n = r.tani(giris, **k)
    return n.get("ad") if n["netice"] == "tanindi" else "TANINMADI"


def variantlar(ad: str) -> set[str]:
    """Bir adın tipik yazılışları: e/a, sh/s, kh/x, ch/c, gh/g, i, o, u, g/q, j/c; iki sıra; böyük/kiçik."""
    evez = [("ə", ["e", "a"]), ("Ə", ["E", "A"]), ("ş", ["s", "sh"]), ("Ş", ["S", "Sh"]),
            ("ç", ["c", "ch"]), ("Ç", ["C", "Ch"]), ("ğ", ["g", "gh"]), ("ı", ["i"]), ("İ", ["I"]),
            ("ö", ["o"]), ("Ö", ["O"]), ("ü", ["u"]), ("Ü", ["U"])]
    netice = {ad}
    for a, bler in evez:
        netice |= {v.replace(a, b) for v in netice for b in bler}
    netice |= {v.replace("x", "kh").replace("X", "Kh") for v in netice}
    netice |= {v.replace("q", "g").replace("Q", "G") for v in netice}
    netice |= {v.replace("c", "j").replace("C", "J") for v in netice if "ch" not in v.lower()}
    netice |= {" ".join(reversed(v.split())) for v in netice}
    netice |= {v.upper() for v in list(netice)[:20]} | {v.lower() for v in list(netice)[:20]}
    return netice


def uydurma_testleri():
    with tempfile.TemporaryDirectory() as q:
        f = Path(q) / "insanlar.md"
        f.write_text(UYDURMA, encoding="utf-8")
        r = adlar.Reyestr(f)

    print("1) Altı forma (sıra və transliterasiya)")
    for g in ["Sənan Həsənxanlı", "Həsənxanlı Sənan", "Hesenxanli Senan", "Senan Hesenxanli",
              "Sanan Hasankhanli", "Hasankhanli Sanan"]:
        yoxla(f"{g!r} -> Sənan Həsənxanlı", ad_of(r, g) == "Sənan Həsənxanlı")

    print("2) Hər şəxs üçün e/a/kh/sh/... variantları")
    for p in r.sexsler:
        if not p["_ad"]:
            continue
        vs = variantlar(p["ad"])
        sehv = [v for v in vs if ad_of(r, v) != p["ad"]]
        yoxla(f"{p['ad']}: {len(vs)} variant" + (f" — tanınmayan: {sehv[:3]}" if sehv else ""), not sehv)

    print("3) Eyni adlı iki nəfər qarışmır")
    yoxla("'Kamal Sınaqov' -> Kamal Sınaqov", ad_of(r, "Kamal Sınaqov") == "Kamal Sınaqov")
    yoxla("'Chaghirli Kamal' -> Kamal Çağırlı", ad_of(r, "Chaghirli Kamal") == "Kamal Çağırlı")
    yoxla("'Kamal' (yalnız ad) -> TANINMADI", ad_of(r, "Kamal") == "TANINMADI")
    yoxla("'Kamal bəy' -> TANINMADI", ad_of(r, "Kamal bəy") == "TANINMADI")
    yoxla("'Kamal Sınaqov Çağırlı' (ikisinə uyğun) -> TANINMADI", ad_of(r, "Kamal Sınaqov Çağırlı") == "TANINMADI")

    print("4) Ata adı (portal forması)")
    yoxla("'Həsənxanlı Sənan Elçin oğlu' -> Sənan Həsənxanlı",
          ad_of(r, "Həsənxanlı Sənan Elçin oğlu") == "Sənan Həsənxanlı")
    yoxla("'XƏLİLOVA CƏMİLƏ VAQİF QIZI' -> Cəmilə Xəlilova", ad_of(r, "XƏLİLOVA CƏMİLƏ VAQİF QIZI") == "Cəmilə Xəlilova")
    yoxla("'Sınaqov Kamal Sənan oğlu' (ata adı başqasının adıdır) -> Kamal Sınaqov",
          ad_of(r, "Sınaqov Kamal Sənan oğlu") == "Kamal Sınaqov")
    yoxla("'Hasankhanli Sanan Elchin oglu' -> Sənan Həsənxanlı",
          ad_of(r, "Hasankhanli Sanan Elchin oglu") == "Sənan Həsənxanlı")

    print("5) Tanınmayan ad")
    for g in ["Nihat Bilinməzov", "Kamal Bilinməzov", "", "Data şöbəsi"]:
        n = r.tani(g)
        yoxla(f"{g!r} -> TANINMADI ({n.get('sebeb', '')})", n["netice"] == "taninmadi")

    print("6) Mail və Redmine id üstünlüyü")
    yoxla("ad başqa, mail Kamal Sınaqovun -> Kamal Sınaqov (mail)",
          r.tani("Başqa Ad <Kamal.Sinaqov@numune.test>")["usul"] == "mail")
    yoxla("--mail jamila.khalilova@... -> Cəmilə Xəlilova", ad_of(r, None, mail="JAMILA.KHALILOVA@numune.test") == "Cəmilə Xəlilova")
    yoxla("redmine_id=12 -> Kamal Çağırlı", ad_of(r, None, redmine_id=12) == "Kamal Çağırlı")
    yoxla("redmine_id='12' (mətn) -> Kamal Çağırlı", ad_of(r, "", redmine_id="12") == "Kamal Çağırlı")
    yoxla("tanınmayan mail + düzgün ad -> ad ilə tanınır",
          r.tani("Şəhla Qasımlı <shq@baska.test>")["usul"] in ("variant", "ad"))
    yoxla("variant sütunu: 'Shahla Gasimli' -> Şəhla Qasımlı", ad_of(r, "Shahla Gasimli") == "Şəhla Qasımlı")
    yoxla("doldurulmamış mail sətri pozmur: 'Reşad Numunali' -> Rəşad Nümunəli", ad_of(r, "Reşad Numunali") == "Rəşad Nümunəli")

    print("7) Şöbə strukturu")
    yoxla("'Proqram təminatı şöbəsi' -> PTŞ", r.sobe_strukturdan("Proqram Teminati Sobesi") == "PTŞ")
    yoxla("alt struktur, üstü PTŞ -> PTŞ", r.sobe_strukturdan("Sanan Hasankhanli", "Proqram təminatı şöbəsi") == "PTŞ")
    yoxla("tanış olmayan struktur -> None", r.sobe_strukturdan("TEXNIKI_DESTEK") is None)

    print("8) Qadağan modul yoxdur (şəbəkə, proses)")
    agac = ast.parse((TEXNIKI / "adlar.py").read_text(encoding="utf-8"))
    mod = {a.name.split(".")[0] for n in ast.walk(agac) if isinstance(n, ast.Import) for a in n.names}
    mod |= {(n.module or "").split(".")[0] for n in ast.walk(agac) if isinstance(n, ast.ImportFrom)}
    qadagan = mod & {"urllib", "requests", "socket", "http", "subprocess", "smtplib", "exchangelib", "os"}
    yoxla(f"importlar: {sorted(mod)}", not qadagan)


def real_testler():
    f = KOK / "bilik" / "adlar-testleri.md"
    if not f.exists():
        print("9) Real hallar: bilik/adlar-testleri.md yoxdur — ATLANDI")
        return
    try:
        r = adlar.Reyestr()
    except FileNotFoundError as e:
        yoxla(f"real reyestr: {e}", False)
        return
    hallar = re.findall(r"^\s*-\s*(.+?)\s*=>\s*(.+?)\s*$", f.read_text(encoding="utf-8"), re.M)
    print(f"9) Real hallar (bilik/adlar-testleri.md): {len(hallar)}")
    for giris, gozle in hallar:
        if giris.startswith("mail:"):
            n = ad_of(r, None, mail=giris[5:].strip())
        elif giris.startswith("redmine:"):
            n = ad_of(r, None, redmine_id=giris[3:].strip())
        else:
            n = ad_of(r, giris)
        yoxla(f"{giris!r} -> {gozle}" + ("" if n == gozle else f" (alındı: {n})"), n == gozle)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    uydurma_testleri()
    real_testler()
    print()
    if XETALAR:
        print(f"NƏTİCƏ: {len(XETALAR)} SƏHV")
        return 1
    print("NƏTİCƏ: hamısı qaydasındadır")
    return 0


if __name__ == "__main__":
    sys.exit(main())
