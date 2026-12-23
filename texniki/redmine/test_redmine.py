"""
Redmine proqramının yoxlanışı. İşə salma:  python texniki/redmine/test_redmine.py

1) Təhlükəsizlik: proqramda POST, PUT, PATCH, DELETE və ya məlumat göndərən kod YOXDUR.
2) Yalnız 6 komanda var: aciq, gecikenler, yaxinlasanlar, tapsiriq, heftelik, strukturlar.
4) heftelik: şöbələrə bölgü (əvvəl struktur, sonra icraçı), strukturlar: məzmunsuz siyahı.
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

# --- 2. Yalnız 6 komanda
alt = next(a for a in rd.parser_qur()._actions if a.dest == "komanda")
yoxla("yalnız 6 komanda var",
      set(alt.choices) == {"aciq", "gecikenler", "yaxinlasanlar", "tapsiriq", "heftelik", "strukturlar"})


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

# --- 4. heftelik: şöbələr üzrə (uydurma reyestrlə)
import tempfile  # noqa: E402
from datetime import date  # noqa: E402

REYESTR = """## Şöbələr

| Şöbə | Qısa ad | Müdir | Hesabat necə gəlir | Hesabat vaxtı | Redmine strukturu |
| --- | --- | --- | --- | --- | --- |
| Data şöbəsi | Data | Kamal Sınaqov | mail | cümə | |
| Şəbəkə şöbəsi | Şəbəkə | Rəşad Nümunəli | mail | cümə | |
| Proqram təminatı şöbəsi | PTŞ | — | portal | — | |

## Şəxslər

| Ad (düzgün yazılış) | Rol | Şöbə | Mail | Portalda görünüşü | Redmine-da görünüşü | Redmine id | Ad variantları |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Kamal Sınaqov | Şöbə müdiri | Data | | | | 11 | |
| Rəşad Nümunəli | Şöbə müdiri | Şəbəkə | | | | 12 | |
| Leyla Təcrübəli | İşçi | PTŞ | | | | | |
| Orxan Sınamalı | İşçi | PTŞ | | | | | |
"""
with tempfile.TemporaryDirectory() as q:
    r1 = Path(q) / "r1.md"
    r1.write_text(REYESTR, encoding="utf-8")
    r2 = Path(q) / "r2.md"
    r2.write_text(REYESTR.replace("| Orxan Sınamalı | İşçi | PTŞ | | | | | |\n", ""), encoding="utf-8")
    k, n = isle("heftelik", "--reyestr", str(r1))
    s = n.get("sobeler", {})
    ids = {x: {b: {t["id"] for t in s[x][b]} for b in ("gorulen", "davam_eden")} for x in s}
    yoxla("heftelik işləyir", k == 0)
    yoxla("PTŞ: davam edən 9101, 9108", ids.get("PTŞ", {}).get("davam_eden") == {9101, 9108})
    yoxla("Data: davam 9103, görülən 9109 (Resolved)", ids.get("Data") == {"gorulen": {9109}, "davam_eden": {9103}})
    yoxla("Şəbəkə: struktur deyil, icraçıya görə 9110 görülən", ids.get("Şəbəkə", {}).get("gorulen") == {9110})
    yoxla("reyestrdə olmayan icraçı, şöbə olmayan struktur -> sobesiz (3)", n["sobesiz_say"] == 3)
    yoxla("taninmadi boşdur", n["taninmadi"] == [])
    k, n = isle("heftelik", "--reyestr", str(r2))
    yoxla("şöbə strukturunda tanınmayan icraçı -> taninmadi, tapşırıq yenə PTŞ-də",
          n["taninmadi"] == [{"kime": "Orxan Sınamalı", "say": 1}] and n["sobe_uzre_say"]["PTŞ"]["davam_eden"] == 2)
    k, n = isle("heftelik", "--reyestr", str(r1), "--yalniz-say")
    yoxla("heftelik --yalniz-say məzmun göstərmir", k == 0 and "sobeler" not in n)
    k, n = isle("heftelik", "--reyestr", str(Path(q) / "yoxdur.md"))
    yoxla("reyestr yoxdursa xəta", k == 1)
# strukturlar: yalnız ad, üst struktur, say və şöbə uyğunluğu — tapşırıq məzmunu yoxdur
k, n = isle("strukturlar")
sahe = {k2 for x in n.get("strukturlar", []) for k2 in x}
yoxla("strukturlar işləyir, yalnız struktur/ust_struktur/layihe/cemi/aciq/sobe sahələri",
      k == 0 and sahe == {"struktur", "ust_struktur", "layihe", "cemi", "aciq", "sobe"})
yoxla("strukturlar: cəmi = test tapşırıqlarının sayı",
      n.get("tapsiriq_cemi") == len(json.loads(rd.TEST_TAPSIRIQLAR.read_text(encoding="utf-8"))["issues"]))
yoxla("strukturlar: test reyestri ilə şöbə strukturları tanınır",
      {x["struktur"]: x["sobe"] for x in n["strukturlar"]}.get("Data şöbəsi") == "Data")
# --reyestr verilməyəndə: test rejimi -> texniki/test-data/insanlar-test.md (real reyestr yox)
k, n = isle("heftelik", "--bas", "2026-12-14", "--son", "2026-12-18")
yoxla("test rejimi, standart reyestr = insanlar-test.md: 3 şöbə, taninmadi boş",
      k == 0 and n["rejim"] == "test" and set(n["sobe_uzre_say"]) == {"PTŞ", "Data", "Şəbəkə"} and n["taninmadi"] == [])
yoxla("hesabat həftəsi: çərşənbə axşamı -> əvvəlki b.e.–cümə",
      rd.hesabat_heftesi(date(2026, 12, 22)) == ("2026-12-14", "2026-12-18"))
yoxla("hesabat həftəsi: cümə -> həmin həftə", rd.hesabat_heftesi(date(2026, 12, 18)) == ("2026-12-14", "2026-12-18"))
yoxla("görülən statuslar ayarla dəyişir (REDMINE_GORULEN_STATUSLAR)",
      (rd.statuslari_qur({"REDMINE_GORULEN_STATUSLAR": "3,5,12"}), rd.GORULEN_STATUSLAR)[1] == {3, 5, 12})
rd.statuslari_qur({})

print()
print("NƏTİCƏ:", "hamısı qaydasındadır" if not xetalar else f"{len(xetalar)} səhv")
sys.exit(1 if xetalar else 0)
