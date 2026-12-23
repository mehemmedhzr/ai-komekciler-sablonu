"""
Brif və ofis ekranının say uyğunluğu testi.   python texniki/test_ofis.py

1) Süni məlumatla brif qurulur: bütün saylar (bölmə başlığı, siyahı + "N daha", brif mətni, bildiriş, kartlar) eynidir.
2) Qəsdən pozulmuş məlumat: yoxla() hər uyğunsuzluğu tutur.
3) qisa səviyyəsində səhifə məlumatında siyahı (adlar, mövzular) yoxdur, saylar var.
4) Proqram uyğunsuzluqda heç nə yazmır və 2 qaytarır.
5) Cümə: həftənin xülasəsi (test rejimi, tarix 25.12.2026 kimi verilir) — xülasə var / yoxdur / tapşırıqlar oxunmayıb /
   poçt oxunmayıb / siyahı kəsilib; cümə axşamı və bazar ertəsi bölmə yoxdur; saylar mənbə ilə uyğundur.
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

# --- 5. Cümə: həftənin xülasəsi (test rejimi; tarix modulların içində əvəz olunur, heç bir fayl yazılmır)
print("\n5) Cümə: həftənin xülasəsi")
import argparse  # noqa: E402
from datetime import datetime  # noqa: E402
import brif_melumat as bm  # noqa: E402
from datetime import date as _D, datetime as _DT  # noqa: E402
P, T = bm.poct, bm.rd
MODULLAR = [bm, o, P, T] + ([T.adlar] if hasattr(T, "adlar") else [])
kohne_attr = {(m, a): getattr(m, a) for m in MODULLAR for a in ("date", "datetime") if hasattr(m, a)}
kohne_fn = {"poct_ac": P.poct_ac, "rd_ac": T.redmine_ac, "brif_fayli": bm.brif_fayli}


def tarix_qoy(gun: _D, saat=(9, 35)):
    class D(_D):
        @classmethod
        def today(cls):
            return cls(gun.year, gun.month, gun.day)

    class DT(_DT):
        @classmethod
        def now(cls, tz=None):
            return cls(gun.year, gun.month, gun.day, *saat)

    for (m, a) in kohne_attr:
        setattr(m, a, D if a == "date" else DT)


def test_tm(kesildi=False):
    t = T.TestRedmine()
    if kesildi:
        t.kesildi = True
    return t


def tm_xeta(_r=None):
    raise T.RedmineXetasi("sınaq: Redmine əlçatmazdır")


def poct_xeta():
    raise P.PoctXetasi("sınaq: poçt əlçatmazdır")


P.poct_ac = lambda: P.TestPoct()                      # həmişə test rejimi (real ayarlardan asılı deyil)
T.redmine_ac = lambda _r=None: test_tm()
bm.brif_fayli = lambda: "netice/brif/sinaq.md"
try:
    CUME, BAS = _D(2026, 12, 25), _DT(2026, 12, 21)
    tarix_qoy(CUME)
    n = bm.yigin()
    h = n.get("hefte", {})
    yoxla("cümə: 'hefte' var, bazar ertəsi..bu gün", n["cume"] and h.get("bas") == "2026-12-21" and h.get("son") == "2026-12-25")
    # mənbə ilə uyğunluq: tapşırıqlar — redmine.py heftelik eyni günlər üçün; poçt — test maillərindən müstəqil sayılır
    tm_menbe = T.k_heftelik(T.TestRedmine(), argparse.Namespace(bas="2026-12-21", son="2026-12-25", reyestr=None,
                                                          yalniz_say=True))["sobe_uzre_say"]
    yoxla("tapşırıq sayları = redmine.py heftelik (21.12–25.12)", h["tapsiriq"].get("sobeler") == tm_menbe and tm_menbe)
    xam = P.TestPoct()._mailler()
    gelen = sum(1 for m in xam if m["tarix"] >= BAS)
    gozleyen = sum(1 for m in xam if m["tarix"] >= BAS and not m["cavablanib"] and m["tarix"] <= _DT(2026, 12, 25, 9, 35))
    yoxla(f"poçt sayları = test mailləri (gələn {gelen}, cavab gözləyən {gozleyen})",
          h["poct"].get("gelen") == gelen and h["poct"].get("cavab_gozleyen") == gozleyen and "verilmir" not in h["poct"])
    yoxla("köməkçiyə çıxan yığcam JSON-da da var", bm.yigcam_cixis(n).get("hefte") == h)

    qeyd = {"mailler": {}, "hefte_xulasesi": [f"Həftədə {gelen} mail gəlib, {gozleyen} hələ cavab gözləyir",
                                              "Şöbələrin işi plan üzrə gedir", "Köhnə gecikənlərə baxmaq lazımdır",
                                              "Dördüncü sətir düşməməlidir"]}
    br = o.brif_qur(n, qeyd)
    md = o.brif_md(br)
    say_setir = o.hefte_say_setirleri(h)
    hb = next(b for b in br["bolmeler"] if b["acar"] == "hefte")
    metn = [e["metn"] for e in hb["elementler"]]
    yoxla("xülasə var: əvvəl proqramın sayları, sonra 3 sətir (4-cü düşür)",
          metn == say_setir + qeyd["hefte_xulasesi"][:3] and "Dördüncü" not in md)
    yoxla("hər şöbənin sayları brif mətnində (mənbə ilə eyni rəqəmlər)",
          all(f"Tapşırıqlar, {s_} (21.12–25.12): görülən {v['gorulen']}, davam edən {v['davam_eden']}, "
              f"30 gündən çox gecikən {v['kohne_geciken']}" in md for s_, v in tm_menbe.items()))
    yoxla("poçt sətri brif mətnində", f"Poçt (21.12–25.12): gələn {gelen} mail, hələ cavab gözləyən {gozleyen}" in md)
    yoxla("xülasə var: uyğunluq yoxlaması keçir, 'hazırlanmadı' yoxdur",
          o.yoxla({"brif": br}, md, o.bildiris(br["saylar"])) == [] and o.HEFTE_HAZIRLANMADI not in md)

    br_u = o.brif_qur(n, {"mailler": {}, "hefte_xulasesi": ["Həftədə 9999 tapşırıq bağlandı", "Plan üzrə gedir"]})
    m_u = [e["metn"] for e in next(b for b in br_u["bolmeler"] if b["acar"] == "hefte")["elementler"]]
    yoxla("proqramda olmayan rəqəmli sətir göstərilmir, qeyd çıxır",
          "Həftədə 9999 tapşırıq bağlandı" not in m_u and "Plan üzrə gedir" in m_u
          and any("göstərilmədi" in x for x in m_u) and br_u["_hefte"]["atildi"] == 1)

    br0 = o.brif_qur(n, {"mailler": {}})
    md0 = o.brif_md(br0)
    yoxla("xülasə yoxdur: brif çıxır, bölmədə saylar + 'hazırlanmadı'",
          o.HEFTE_HAZIRLANMADI in md0 and all(x in md0 for x in say_setir) and br0["_hefte"]["hazirlanmadi"])
    yoxla("xülasə yoxdur: uyğunluq yoxlaması keçir (ok: false yoxdur)", o.yoxla({"brif": br0}, md0, o.bildiris(br0["saylar"])) == [])
    yoxla("bildiriş xülasədən asılı deyil", o.bildiris(br0["saylar"]) == o.bildiris(br["saylar"]))
    p_ = copy.deepcopy(br0)
    p_["bolmeler"] = [b for b in p_["bolmeler"] if b["acar"] != "hefte"]
    yoxla("cümə bölməsi itsə — yoxla tutur", any("Həftənin xülasəsi" in x for x in o.yoxla({"brif": p_})))

    T.redmine_ac = tm_xeta
    nt = bm.yigin()
    mdt = o.brif_md(o.brif_qur(nt, {"mailler": {}, "hefte_xulasesi": ["Poçt işi qaydasındadır"]}))
    yoxla("Tapşırıqlar oxunmayıb: 'Tapşırıqlar oxunmadı' açıq yazılır, tapşırıq sayı yoxdur, poçt sayları qalır",
          "xeta" in nt["hefte"]["tapsiriq"] and "Tapşırıqlar oxunmadı (21.12–25.12): RedmineXetasi: sınaq: Redmine əlçatmazdır — tapşırıq sayları yoxdur" in mdt
          and "Tapşırıqlar, " not in mdt and f"gələn {gelen} mail" in mdt)
    T.redmine_ac = lambda _r=None: test_tm(kesildi=True)
    nk = bm.yigin()
    mdk = o.brif_md(o.brif_qur(nk, {"mailler": {}}))
    yoxla("Tapşırıq siyahısı kəsilib: sayları verilmir, səbəb yazılır",
          "sobeler" not in nk["hefte"]["tapsiriq"] and "Tapşırıq sayları verilmir" in mdk and "Tapşırıqlar, " not in mdk)
    T.redmine_ac = lambda _r=None: test_tm()
    P.poct_ac = poct_xeta
    npx = bm.yigin()
    mdp = o.brif_md(o.brif_qur(npx, {"mailler": {}}))
    yoxla("poçt oxunmayıb: 'Poçt oxunmadı' açıq yazılır, tapşırıq sayları qalır",
          "Poçt oxunmadı (21.12–25.12)" in mdp and "gələn" not in mdp.split("Həftənin xülasəsi")[1] and "Tapşırıqlar, " in mdp)
    P.poct_ac = lambda: P.TestPoct()

    class KesikPoct:
        rejim = "ews"
        cavabsiz_tam_qeder = _DT(2026, 12, 23, 10, 0)     # siyahı yalnız çərşənbədən yenilər üçün tamdır

        def say(self, bas):
            return 120
    hp = bm.hefte_poct(KesikPoct(), [{"tarix": _DT(2026, 12, 24)}], BAS)
    yoxla("poçt siyahısı həftənin əvvəlinə çatmayıb: cavab gözləyən sayı verilmir, gələn verilir",
          hp.get("gelen") == 120 and "cavab_gozleyen" not in hp and hp.get("verilmir"))
    KesikPoct.cavabsiz_tam_qeder = _DT(2026, 12, 18, 10, 0)
    yoxla("siyahı həftədən köhnəyə qədər tamdırsa: say verilir",
          bm.hefte_poct(KesikPoct(), [{"tarix": _DT(2026, 12, 24)}, {"tarix": _DT(2026, 12, 19)}], BAS).get("cavab_gozleyen") == 1)

    for gun, ad in ((_D(2026, 12, 24), "cümə axşamı"), (_D(2026, 12, 28), "bazar ertəsi")):
        tarix_qoy(gun)
        ng = bm.yigin()
        mdg = o.brif_md(o.brif_qur(ng, {"mailler": {}, "hefte_xulasesi": ["Bu sətir çıxmamalıdır"]}))
        yoxla(f"{ad}: 'hefte' yoxdur, bölmə çıxmır", not ng["cume"] and "hefte" not in ng
              and "Həftənin xülasəsi" not in mdg and "Bu sətir" not in mdg)
finally:
    for (m, a), v in kohne_attr.items():
        setattr(m, a, v)
    P.poct_ac, T.redmine_ac, bm.brif_fayli = kohne_fn["poct_ac"], kohne_fn["rd_ac"], kohne_fn["brif_fayli"]

print("\nNƏTİCƏ:", "hamısı qaydasındadır" if not xetalar else f"{len(xetalar)} səhv")
sys.exit(1 if xetalar else 0)
