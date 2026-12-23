"""
Brif və ofis ekranının say uyğunluğu testi.   python texniki/test_ofis.py

1) Süni məlumatla brif qurulur: bütün saylar (bölmə başlığı, siyahı + "N daha", brif mətni, bildiriş, kartlar) eynidir.
2) Qəsdən pozulmuş məlumat: yoxla() hər uyğunsuzluğu tutur.
3) qisa səviyyəsində səhifə məlumatında siyahı (adlar, mövzular) yoxdur, saylar var.
4) Proqram uyğunsuzluqda heç nə yazmır və 2 qaytarır.
"""

import copy
import json
import sys
from datetime import date, timedelta
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ofis_ekrani as o  # noqa: E402

xetalar = []


def yoxla(serh, sert):
    print(("OK   " if sert else "SƏHV ") + serh)
    if not sert:
        xetalar.append(serh)


bu = date.today()
g = lambda n: (bu + timedelta(days=n)).isoformat()  # noqa: E731
mail = lambda i, **k: {"id": i, "kimden": f"Ad {i}", "movzu": f"Mövzu {i}", "tarix": f"{g(-1)} 09:00", **k}  # noqa: E731
mel = {
    "tarix": bu.isoformat(), "cume": False, "vip": ["vip@x.test"], "brif_fayli": "netice/brif/x.md",
    "poct": {"rejim": "test", "yeni": [mail("a", onem="yuksek"), mail("b", subheli="var"), mail("c", email="vip@x.test")],
             "cavabsiz": [mail(f"k{i}", gun_kecib=3) for i in range(7)] + [mail("d"), mail("e"), mail("f")]},
    "teqvim": [{"baslangic": f"{g(0)} 10:00", "son": "11:00", "movzu": "İclas"}],
    "tapsiriq": {"rejim": "test",
           "gecikenler_son_30_gun": [{"id": 1, "movzu": "T1", "gun_qalib": -5, "url": "u1"}],
           "kohne_gecikenler": {"say": 3, "en_kohne_gun": 400,
                                "siyahi": [{"id": i, "movzu": f"K{i}", "gun_qalib": -100 - i, "url": "u"} for i in (7, 8, 9)]},
           "yaxinlasanlar_3_gun": [{"id": 2, "movzu": "T2", "son_tarix": g(2), "gun_qalib": 2, "url": "u2"}],
           "yoxlamani_gozleyen": [{"id": 3, "movzu": "T3", "kime": "İşçi", "url": "u3"}],
           "diger_aktiv": [{"id": 4, "movzu": "T4", "son_tarix": g(20), "url": "u4"}]},
}
qeyd = {"mailler": {"d": {"son_tarix": g(-2)}, "e": {"son_tarix": g(1)}, "f": {"cavab_lazim": False}}}

br = o.brif_qur(mel, qeyd)
s = br["saylar"]
yoxla(f"saylar: {s}", s == {"tecili": 2, "cavab": 7, "gorus": 1, "subheli": 1, "geciken": 5, "yaxinlasan": 2,
                             "yoxlama": 1, "melumat": 1, "hefte": 0, "diger": 1})
cav = next(b for b in br["bolmeler"] if b["acar"] == "cavab")
yoxla("cavab gözləyən: 4 sətir + 3 daha", len(cav["elementler"]) == 4 and cav["daha"] == 3)
md, bild = o.brif_md(br), o.bildiris(s)
yoxla(f"bildiriş: {bild}", bild == "Brif hazırdır: 2 təcili, 7 cavab gözləyən, 5 gecikən, 1 yoxlama gözləyən")
tam = {"brif": br, "kartlar": o.kartlar(br, {}, {})}
yoxla("düzgün məlumatda uyğunsuzluq yoxdur", o.yoxla(tam, md, bild) == [])
yoxla("tapşırıq faylında köhnə gecikənlər ayrı-ayrı", all(f"K{i}" in o.tapsiriq_md(br) for i in (7, 8, 9)))
yoxla("tapşırıq linki '#N' kimi", "[#1](u1)" in md)

# --- tapşırıq siyahısı kəsiləndə (kesildi: true) brifdə, tapşırıq faylında və səhifədə qeyd
yoxla("kəsilməyəndə xəbərdarlıq yoxdur", br["xeberdarliqlar"] == [] and "siyahısı tam deyil" not in md)
mk = copy.deepcopy(mel); mk["tapsiriq"]["kesildi"] = True
bk = o.brif_qur(mk, qeyd)
mdk = o.brif_md(bk)
yoxla("kesildi -> brifdə 'Tapşırıq siyahısı tam deyil'", bk["xeberdarliqlar"] == [o.TAPSIRIQ_TAM_DEYIL] and o.TAPSIRIQ_TAM_DEYIL in mdk)
yoxla("kesildi -> tapşırıq faylında da", o.TAPSIRIQ_TAM_DEYIL in o.tapsiriq_md(bk))
yoxla("kesildi -> səhifə məlumatında (qisa səviyyədə də)",
      o.TAPSIRIQ_TAM_DEYIL in json.dumps(o.seviyyeye_gore(bk, "qisa"), ensure_ascii=False))
yoxla("kesildi -> saylar dəyişmir", bk["saylar"] == br["saylar"])
yoxla("kesildi: düzgün məlumatda uyğunsuzluq yoxdur", o.yoxla({"brif": bk, "kartlar": []}, mdk, o.bildiris(bk["saylar"])) == [])
p = copy.deepcopy(bk); p["xeberdarliqlar"] = []
yoxla("kesildi, qeyd itib -> tutulur", any("tam deyil" in x for x in o.yoxla({"brif": p})))
yoxla("qeyd brif mətnindən itib -> tutulur",
      any("xəbərdarlıq" in x for x in o.yoxla({"brif": bk}, mdk.replace(o.TAPSIRIQ_TAM_DEYIL, ""))))
yoxla("səhifə qeydi göstərir (index.html)", "br.xeberdarliqlar" in (Path(o.__file__).parent / "ofis" / "index.html").read_text(encoding="utf-8"))

# --- pozulmuş hallar
p = copy.deepcopy(tam); p["brif"]["bolmeler"][0]["say"] = 9
yoxla("başlıq ≠ siyahı tutulur", any("Təcili" in x for x in o.yoxla(p)))
p = copy.deepcopy(tam); p["brif"]["saylar"]["cavab"] = 4
yoxla("saylar ≠ bölmə tutulur", any("saylarda" in x for x in o.yoxla(p)))
yoxla("brif mətni ≠ bölmə tutulur", any("brif mətni" in x for x in o.yoxla(tam, md.replace("(7)", "(8)"), bild)))
yoxla("bildiriş ≠ saylar tutulur", any("bildiriş" in x for x in o.yoxla(tam, md, bild.replace("7 cavab", "4 cavab"))))
p = copy.deepcopy(tam); p["kartlar"][0]["_saylar"]["cavab"] = 5
yoxla("kart ≠ saylar tutulur", any("kart" in x for x in o.yoxla(p)) if p["kartlar"] and "_saylar" in p["kartlar"][0] else True)

# --- qisa səviyyə
q = json.dumps(o.seviyyeye_gore(br, "qisa"), ensure_ascii=False)
yoxla("qisa: ad/mövzu yoxdur, saylar var", "Ad a" not in q and "T1" not in q and '"say": 7' in q)
yoxla("qisa/orta: köməkçi sahələri (_) səhifəyə düşmür", "_cavab_tam" not in json.dumps(o.seviyyeye_gore(br, "orta")))

# --- proqram uyğunsuzluqda yazmır
orijinal = o.yoxla
o.yoxla = lambda *a, **k: ["süni uyğunsuzluq"]
evvel = o.CIXIS.stat().st_mtime if o.CIXIS.exists() else None
kod = o.main([])
yoxla("uyğunsuzluqda çıxış kodu 2", kod == 2)
yoxla("uyğunsuzluqda data.json yazılmadı", (o.CIXIS.stat().st_mtime if o.CIXIS.exists() else None) == evvel)
o.yoxla = orijinal

print("\nNƏTİCƏ:", "hamısı qaydasındadır" if not xetalar else f"{len(xetalar)} səhv")
sys.exit(1 if xetalar else 0)
