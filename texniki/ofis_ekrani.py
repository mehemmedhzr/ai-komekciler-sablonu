"""
Brif və ofis ekranı — BÜTÜN SAYLAR BURADA, BİR DƏFƏ hesablanır.

    python texniki/ofis_ekrani.py --brif   # səhər: brif + tam siyahılar + data.json + bildiriş mətni
    python texniki/ofis_ekrani.py          # radar/hesabatdan sonra: yalnız data.json (son brif saxlanılır)

--brif üçün giriş:
  netice/brif/melumat.json  — texniki/brif_melumat.py yazır (poçt, təqvim, tapşırıqlar)
  netice/brif/qeydler.json  — model yazır: hər mail üçün qiymətləndirmə (SAY YOX):
      {"mailler": {"<id>": {"qisa": "...", "son_tarix": "YYYY-MM-DD"|null,
                            "tecili": true|false, "cavab_lazim": true|false}},
       "hefte_xulasesi": ["...", ...]}          # yalnız cümə: ən çox 2 sətir şərh, rəqəmsiz

"Həftənin xülasəsi" (yalnız cümə): əvvəl proqramın say sətirləri (melumat.json → "hefte"; Redmine sayları "Redmine-da" ilə,
oxunmayan mənbə açıq yazılır), sonra köməkçinin ən çox 2 sətir şərhi — yalnız diqqət tələb edən, sayları təkrarlamadan.
Şərhdə rəqəm varsa — o sətir göstərilmir (qeyd çıxır). Şərh yoxdursa — "hazırlanmadı" sətri; brif yenə çıxır.
"Əlavə diqqət tələb edən məsələ yoxdur" adi şərh sayılır.

Çıxış (yalnız uyğunluq yoxlaması keçəndə yazılır):
  brif mətni (netice/brif/...md), netice/poct/<tarix>-cavab-gozleyen.md, netice/tapsiriqlar/<tarix>.md,
  netice/brif/son-brif.json, netice/ofis/data.json; ekrana: {"ok", "brif_fayli", "bildiris"}.

Uyğunluq yoxlaması (yoxla): hər bölmənin sayı = siyahıdakı elementlər (+ "N daha", + qrup sətirləri);
"saylar" = bölmə sayları; brif mətnindəki başlıq sayları və bəndlər = bölmələr; bildiriş = saylar.
Uyğunsuzluq olsa: heç nə yazılmır, xəta qaytarılır (çıxış kodu 2) — səhifə yenilənmir.

Səviyyə (bilik/ofis-ekrani.md): qisa — yalnız saylar, kartlar, radar; orta — + siyahılar.
Heç vaxt: qaralama mətni, mailin tam mətni, portal hesabatlarının məzmunu.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
NETICE = KOK / "netice"
AYAR = KOK / "bilik" / "ofis-ekrani.md"
MELUMAT = NETICE / "brif" / "melumat.json"
QEYDLER = NETICE / "brif" / "qeydler.json"
SON_BRIF = NETICE / "brif" / "son-brif.json"
CIXIS = NETICE / "ofis" / "data.json"

GUNLER = ["bazar ertəsi", "çərşənbə axşamı", "çərşənbə", "cümə axşamı", "cümə", "şənbə", "bazar"]
CAVAB_HEDDI = 4       # brifdə cavab gözləyən ən çox neçə sətir
MELUMAT_HEDDI = 2     # "Məlumat üçün" ən çox neçə sətir
TM_QEYD = "Yalnız daxili şəbəkədə açıla bilər"

# bölmələr: açar, ad, sayın bildirişdə adı
BOLMELER = [
    ("tecili", "Təcili", "təcili"),
    ("cavab", "Cavab gözləyən maillər", "cavab gözləyən"),
    ("gorus", "Bu günün görüşləri", None),
    ("subheli", "⚠️ Şübhəli", None),
    ("geciken", "Gecikən", "gecikən"),
    ("yaxinlasan", "Yaxınlaşan (3 gün)", None),
    ("yoxlama", "Yoxlamanı gözləyən", "yoxlama gözləyən"),
    ("melumat", "Məlumat üçün", None),
    ("hefte", "Həftənin xülasəsi", None),
]
TAPSIRIQ_BOLMELERI = ["geciken", "yaxinlasan", "yoxlama", "diger"]
HEFTE_SETIR = 2       # köməkçinin həftə şərhi: ən çox neçə sətir (rəqəmsiz — saylar yuxarıdadır)
HEFTE_HAZIRLANMADI = "Xülasə hazırlanmadı: köməkçi bu həftə üçün şərh yazmayıb (yuxarıdakı saylar proqramdandır)"
HEFTE_SAKIT = "Əlavə diqqət tələb edən məsələ yoxdur"
# hesabatı Redmine-dan kənar gələn şöbələr: işi Redmine sayına tam düşmür (reyestrdə "Hesabat necə gəlir")
HESABAT_QEYDI = {"portal": "Portal hesabatları bu saya daxil deyil"}


class UygunsuzluqXetasi(Exception):
    pass


# ---------------------------------------------------------------- köməkçilər

def seviyye() -> str:
    if AYAR.exists():
        m = re.search(r"^Səviyyə:\s*(qisa|orta)\s*$", AYAR.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1)
    return "qisa"


def oxu_json(f: Path, standart=None):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else standart


def tarix_metni(t: str) -> str:
    d = date.fromisoformat(t)
    ferq = (d - date.today()).days
    if ferq == 0:
        return "bu gün"
    if ferq == 1:
        return "sabah"
    return f"{d:%d.%m} ({GUNLER[d.weekday()]})"


def bos_ad(f: Path) -> Path:
    n, yol = 1, f
    while yol.exists():
        n += 1
        yol = f.with_name(f"{f.stem}-{n}{f.suffix}")
    return yol


def el(metn: str, link: str | None = None, link_metn: str | None = None, qrup: int | None = None) -> dict:
    """qrup: bu bir sətir neçə elementi əvəz edir (məs. "Köhnə gecikənlər: 3 tapşırıq")."""
    d = {"metn": metn}
    if link:
        d["link"], d["link_metn"] = link, link_metn
    if qrup is not None:
        d["qrup"] = qrup
    return d


def bolme(acar: str, ad: str, elementler: list[dict], hedd: int | None = None) -> dict:
    cem = sum(e.get("qrup", 1) for e in elementler)
    gos = elementler if hedd is None else elementler[:hedd]
    return {"acar": acar, "ad": ad, "say": cem, "elementler": gos,
            "daha": cem - sum(e.get("qrup", 1) for e in gos)}


# ---------------------------------------------------------------- brif qurmaq

def hefte_say_setirleri(h) -> list[str]:
    """Həftənin sayları — yalnız proqramdan (brif_melumat.py → "hefte"). Oxunmayan mənbə açıq yazılır."""
    if not isinstance(h, dict) or not h.get("bas"):
        return ["Həftənin sayları hesablanmayıb: brif_melumat.py cümə məlumatı verməyib"]
    araliq = f"{date.fromisoformat(h['bas']):%d.%m}–{date.fromisoformat(h['son']):%d.%m}"
    s = []
    t = h.get("tapsiriq") or {"xeta": "məlumat yoxdur"}
    if "xeta" in t:
        s.append(f"Tapşırıqlar oxunmadı ({araliq}): {t['xeta']} — tapşırıq sayları yoxdur")
    elif "verilmir" in t:
        s.append(f"{t['verilmir']} ({araliq})")
    elif not t.get("sobeler"):
        s.append(f"Redmine-da şöbələr üzrə tapşırıq yoxdur ({araliq})")
    else:
        for sobe, v in sorted(t["sobeler"].items()):
            bag = f"Redmine-da bağlanan {v['gorulen']}" if v["gorulen"] else "Redmine-da bağlanan tapşırıq yoxdur"
            x = f"{sobe} ({araliq}): {bag}; davam edən {v['davam_eden']}, 30 gündən çox gecikən {v['kohne_geciken']}"
            q = HESABAT_QEYDI.get(str(v.get("hesabat", "")).strip().lower())
            s.append(x + (f". {q}" if q else ""))
    p = h.get("poct") or {"xeta": "məlumat yoxdur"}
    if "xeta" in p:
        s.append(f"Poçt oxunmadı ({araliq}): {p['xeta']} — poçt sayları yoxdur")
    else:
        hisse = ([f"gələn {p['gelen']} mail"] if "gelen" in p else []) + \
                ([f"onlardan {p['cavab_yazilmayib']} mailə cavab yazılmayıb"] if "cavab_yazilmayib" in p else [])
        if hisse:
            s.append(f"Poçt ({araliq}): " + ", ".join(hisse))
        s += [f"Poçt: {x}" for x in p.get("verilmir", [])]
    return s


def hefte_bolmesi(h, xulase) -> tuple[list[dict], dict]:
    """Proqramın say sətirləri + köməkçinin ən çox HEFTE_SETIR sətir şərhi (rəqəmsiz: saylar təkrarlanmır)."""
    saylar = hefte_say_setirleri(h)
    qebul, atildi = [], 0
    for x in [str(x).strip() for x in (xulase or []) if str(x).strip()][:HEFTE_SETIR]:
        if re.search(r"\d", x):
            atildi += 1
        else:
            qebul.append(x)
    elementler = [el(x) for x in saylar] + [el(x) for x in qebul]
    if atildi:
        elementler.append(el(f"{atildi} şərh sətri göstərilmədi: şərhdə rəqəm olmamalıdır, saylar yuxarıdadır"))
    if not qebul:
        elementler.append(el(HEFTE_HAZIRLANMADI))
    return elementler, {"say_setri": len(saylar), "xulase": len(qebul), "atildi": atildi, "hazirlanmadi": not qebul}


def tm_el(t: dict, tip: str) -> dict:
    kim = f" — icraçı: {t['kime']}" if t.get("nov") == "verdiyim" and t.get("kime") else ""
    if tip == "geciken":
        qalan = f" — {-t['gun_qalib']} gün gecikir"
    elif tip == "yaxinlasan":
        qalan = f" — son tarix: {tarix_metni(t['son_tarix'])}"
    elif tip == "yoxlama":
        qalan, kim = f" — {t.get('kime') or 'icraçı'} həll edib", ""
    else:
        qalan = f" — son tarix: {tarix_metni(t['son_tarix'])}" if t.get("son_tarix") else ""
    return el(f"{t['movzu']}{kim}{qalan}", t.get("url"), f"#{t['id']}")


def brif_qur(mel: dict, qeyd: dict) -> dict:
    bu_gun = date.today()
    vip = set(mel.get("vip", []))
    qm = qeyd.get("mailler", {})
    b = {k: [] for k, _, _ in BOLMELER}
    b["diger"] = []

    poct = mel.get("poct", {})
    mailler = (poct.get("yeni", []) + poct.get("cavabsiz", [])) if "xeta" not in poct else []
    goruldu = set()
    for m in sorted(mailler, key=lambda x: x["tarix"]):
        if m["id"] in goruldu:
            continue
        goruldu.add(m["id"])
        q = qm.get(m["id"], {})
        qisa = (q.get("qisa") or m["movzu"]).strip()
        son = q.get("son_tarix")
        metn = f"{m['kimden']}: {qisa}"
        if m.get("subheli"):
            mv = re.sub(rf"^{re.escape(m['kimden'])}\s*:\s*", "", m["movzu"])
            b["subheli"].append(el(f"{m['kimden']}: {mv} — mətndə AI-yə ünvanlanmış göstəriş var, icra edilmədi"))
            continue
        if m.get("cavablanib"):
            continue
        tecili = bool(q.get("tecili") or m.get("onem") == "yuksek" or m.get("email") in vip
                      or (son and date.fromisoformat(son) == bu_gun))
        if tecili:
            b["tecili"].append(el(metn + (f" — {tarix_metni(son)}" if son and date.fromisoformat(son) != bu_gun else "")))
        elif son and date.fromisoformat(son) < bu_gun:
            b["geciken"].append(el(f"{metn} — {(bu_gun - date.fromisoformat(son)).days} gün gecikir"))
        elif son and (date.fromisoformat(son) - bu_gun).days <= 3:
            b["yaxinlasan"].append(el(f"{metn} — son tarix: {tarix_metni(son)}"))
        elif q.get("cavab_lazim", True):
            gun = m.get("gun_kecib")
            elave = f" — {gun} gündür cavabsız" if gun and gun >= 2 else ""
            elave += f" — son tarix: {tarix_metni(son)}" if son else ""
            b["cavab"].append(el(metn + elave))
        else:
            b["melumat"].append(el(metn))

    teq = mel.get("teqvim", [])
    if isinstance(teq, list):
        for g in teq:
            b["gorus"].append(el(f"{g['baslangic'][11:16]}–{g['son']} {g['movzu']}"
                                 + (f" ({g['yer']})" if g.get("yer") else "")))

    tp = mel.get("tapsiriq", {})
    if "xeta" not in tp:
        for t in tp.get("gecikenler_son_30_gun", []):
            b["geciken"].append(tm_el(t, "geciken"))
        k = tp.get("kohne_gecikenler", {})
        kohne_tam = [tm_el(t, "geciken") for t in k.get("siyahi", [])]
        if k.get("say"):
            b["geciken"].append(el(f"Köhnə gecikənlər (30 gündən çox): {k['say']} tapşırıq, ən köhnəsi {k['en_kohne_gun']} gün",
                                   qrup=k["say"]))
        for t in tp.get("yaxinlasanlar_3_gun", []):
            b["yaxinlasan"].append(tm_el(t, "yaxinlasan"))
        for t in tp.get("yoxlamani_gozleyen", []):
            b["yoxlama"].append(tm_el(t, "yoxlama"))
        for t in tp.get("diger_aktiv", []):
            b["diger"].append(tm_el(t, "diger"))

    hefte_info = None
    if mel.get("cume"):
        b["hefte"], hefte_info = hefte_bolmesi(mel.get("hefte"), qeyd.get("hefte_xulasesi"))

    hedd = {"cavab": CAVAB_HEDDI, "melumat": MELUMAT_HEDDI}
    bolmeler = [bolme(k, ad, b[k], hedd.get(k)) for k, ad, _ in BOLMELER]
    tapsiriq = [bolme(k, ad, b[k]) for k, ad, _ in BOLMELER if k in TAPSIRIQ_BOLMELERI] + \
               [bolme("diger", "Digər açıq tapşırıqlar", b["diger"])]
    saylar = {x["acar"]: x["say"] for x in bolmeler}
    saylar["diger"] = len(b["diger"])

    xetalar = [f"{ad}: {v['xeta']}" for ad, v in (("Poçt", poct), ("Tapşırıqlar", tp)) if isinstance(v, dict) and "xeta" in v]
    if isinstance(teq, dict) and "xeta" in teq:
        xetalar.append(f"Təqvim: {teq['xeta']}")
    xeberdarliqlar = [TAPSIRIQ_TAM_DEYIL] if isinstance(tp, dict) and tp.get("kesildi") else []
    gun = date.fromisoformat(mel["tarix"])
    return {"basliq": f"Səhər brifi — {GUNLER[gun.weekday()]}, {gun:%d.%m.%Y}",
            "tarix": mel["tarix"], "vaxt": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "saylar": saylar, "bolmeler": bolmeler, "tapsiriqlar": tapsiriq,
            "rejim": {"poct": poct.get("rejim", "?"), "tapsiriq": tp.get("rejim", "?")},
            "xetalar": xetalar, "xeberdarliqlar": xeberdarliqlar, "_cavab_tam": b["cavab"], "_melumat_tam": b["melumat"],
            "_kohne_tam": kohne_tam if "xeta" not in tp else [],
            "_tapsiriq_kesildi": bool(isinstance(tp, dict) and tp.get("kesildi")),
            "_cume": bool(mel.get("cume")), "_hefte": hefte_info}


TAPSIRIQ_TAM_DEYIL = ("Tapşırıq siyahısı tam deyil: proqram qoruyucu həddə çatıb, bəzi tapşırıqlar oxunmayıb — "
                      "tapşırıq sayları real saydan az ola bilər")


def bildiris(s: dict) -> str:
    hisseler = [f"{s[k]} {ad}" for k, _, ad in BOLMELER if ad and s.get(k)]
    return "Brif hazırdır: " + (", ".join(hisseler) if hisseler else "vacib heç nə yoxdur")


def el_md(e: dict) -> str:
    return (f"[{e['link_metn']}]({e['link']}) " if e.get("link") else "") + e["metn"]


def brif_md(br: dict) -> str:
    s = [f"# {br['basliq']}", ""]
    for x in br["bolmeler"]:
        if not x["say"]:
            continue
        s += [f"## {x['ad']} ({x['say']})"] + [f"- {el_md(e)}" for e in x["elementler"]]
        if x["daha"]:
            s.append(f"- +{x['daha']} mail daha, bax: netice/poct/")
        s.append("")
    for x in br.get("xeberdarliqlar", []):
        s.append(f"⚠️ {x}")
    for x in br["xetalar"]:
        s.append(f"_Oxunmadı — {x}_")
    s.append(f"_Poçt: {br['rejim']['poct']} rejimi. Tapşırıqlar: {br['rejim']['tapsiriq']} rejimi._")
    return "\n".join(s) + "\n"


def tapsiriq_md(br: dict) -> str:
    """Tam siyahı: köhnə gecikənlər də ayrı-ayrı (başlıq sayı brifdəki ilə eynidir)."""
    s = [f"# Tapşırıqlar — {br['tarix']}", ""] + [f"⚠️ {x}\n" for x in br.get("xeberdarliqlar", [])]
    for x in br["tapsiriqlar"]:
        if not x["say"]:
            continue
        s.append(f"## {x['ad']} ({x['say']})")
        for e in x["elementler"]:
            if "qrup" in e and br.get("_kohne_tam"):
                s += [f"- {el_md(k)}" for k in br["_kohne_tam"]]
            else:
                s.append(f"- {el_md(e)}")
        s.append("")
    return "\n".join(s)


def cavab_md(br: dict) -> str:
    s = [f"# Cavab gözləyən maillər — {br['tarix']} ({len(br['_cavab_tam'])})", ""]
    s += [f"- {el_md(e)}" for e in br["_cavab_tam"]] or ["- yoxdur"]
    if br.get("_melumat_tam"):
        s += ["", f"## Məlumat üçün ({len(br['_melumat_tam'])})"] + [f"- {el_md(e)}" for e in br["_melumat_tam"]]
    return "\n".join(s) + "\n"


# ---------------------------------------------------------------- uyğunluq yoxlaması

def yoxla(data: dict, md: str | None = None, bild: str | None = None) -> list[str]:
    x = []
    br = data.get("brif") or {}
    saylar = br.get("saylar", {})
    for grup in ("bolmeler", "tapsiriqlar"):
        for b in br.get(grup, []):
            if "elementler" in b:
                cem = sum(e.get("qrup", 1) for e in b["elementler"]) + b.get("daha", 0)
                if cem != b["say"]:
                    x.append(f"{b['ad']}: başlıqda {b['say']}, siyahıda {cem}")
            if b["acar"] in saylar and saylar[b["acar"]] != b["say"]:
                x.append(f"{b['ad']}: saylarda {saylar[b['acar']]}, bölmədə {b['say']}")
    if md is not None:
        for b in br.get("bolmeler", []):
            if not b["say"]:
                continue
            m = re.search(rf"^## {re.escape(b['ad'])} \((\d+)\)\n((?:- .*\n)*)", md, re.M)
            if not m:
                x.append(f"brif mətni: '{b['ad']}' bölməsi yoxdur")
                continue
            bendler = m.group(2).splitlines()
            def ced(s):
                m1 = re.fullmatch(r"- \+(\d+) mail daha, bax: .*", s)
                m2 = re.match(r"- Köhnə gecikənlər[^:]*: (\d+) tapşırıq", s)
                return int(m1.group(1)) if m1 else int(m2.group(1)) if m2 else 1
            cem = sum(ced(s) for s in bendler)
            if int(m.group(1)) != b["say"] or cem != b["say"]:
                x.append(f"brif mətni '{b['ad']}': başlıq {m.group(1)}, bənd {cem}, gözlənilən {b['say']}")
    if br and br.get("_cume") and not any(b["acar"] == "hefte" and b["say"] for b in br.get("bolmeler", [])):
        x.append("cümədir, amma 'Həftənin xülasəsi' bölməsi yoxdur")
    if br and br.get("_tapsiriq_kesildi") and TAPSIRIQ_TAM_DEYIL not in br.get("xeberdarliqlar", []):
        x.append("tapşırıq siyahısı kəsilib, amma 'Tapşırıq siyahısı tam deyil' qeydi yoxdur")
    if md is not None and br.get("xeberdarliqlar") and any(w not in md for w in br["xeberdarliqlar"]):
        x.append("brif mətnində xəbərdarlıq qeydi yoxdur")
    if bild is not None and bild != bildiris(saylar):
        x.append("bildiriş mətni saylarla uyğun deyil")
    for k in data.get("kartlar", []):
        if k.get("_saylar") and any(saylar.get(a) != v for a, v in k["_saylar"].items()):
            x.append(f"kart '{k['ad']}': saylar brifdəkindən fərqlidir")
    return x


# ---------------------------------------------------------------- radar, hesabat, kartlar

def son_fayl(qovluq: str, sablon: str = "*.md") -> Path | None:
    q = NETICE / qovluq
    f = [x for x in q.glob(sablon) if x.is_file()] if q.exists() else []
    return max(f, key=lambda x: x.stat().st_mtime) if f else None


def vaxt(f: Path | None) -> str | None:
    return datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if f else None


def temiz(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return re.sub(r"[*_`]", "", s).strip()


def ilk_cumleler(s: str, n: int = 2) -> str:
    c = re.split(r"(?<=[.!?])\s+", s.strip())
    return " ".join(c[:n])


def radar() -> dict:
    f = son_fayl("radar")
    if not f:
        return {}
    xeberler, cari = [], None
    for s in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+\d+\.\s+(.*)", s)
        if m:
            cari = {"basliq": temiz(m.group(1))}
            xeberler.append(cari)
        elif cari is not None and s.startswith("**Bizə necə toxunur:**"):
            t = s.split(":**", 1)[1].split("*Departament")[0]
            cari["tesir"] = ilk_cumleler(temiz(t))
        elif cari is not None and s.startswith("Mənbə:") and "link" not in cari:
            m2 = re.search(r"https?://[^\s;,]+", s)
            if m2:
                cari["link"] = m2.group(0)
    return {"vaxt": vaxt(f), "xeberler": xeberler}


def hesabat(sev: str) -> dict:
    f = son_fayl("hesabat")
    if not f:
        return {}
    basliq, bols, cari = "", [], None
    for s in f.read_text(encoding="utf-8").splitlines():
        if s.startswith("# ") and not basliq:
            basliq = temiz(s[2:])
        elif s.startswith("## "):
            cari = {"ad": temiz(re.sub(r"^[\d.]+\s*", "", s[3:])), "bendler": []}
            bols.append(cari)
        elif cari is not None and re.match(r"^\s*-\s+", s):
            cari["bendler"].append(temiz(re.sub(r"^\s*-\s+", "", s)))
    d = {"basliq": basliq, "vaxt": vaxt(f), "bolmeler": [{"ad": b["ad"], "say": len(b["bendler"])} for b in bols]}
    if sev == "orta":
        d["catismayanlar"] = [x for b in bols if "çatışmayan" in b["ad"].lower() for x in b["bendler"]]
    return d


def kartlar(br: dict, rd: dict, hs: dict) -> list[dict]:
    s = br.get("saylar", {})
    qaralama = len(list((NETICE / "poct" / "qaralamalar").glob("*.md"))) if (NETICE / "poct" / "qaralamalar").exists() else 0
    sened = len(list((NETICE / "sened").glob("*.md"))) if (NETICE / "sened").exists() else 0
    tanim = {
        "bas-komekci": ("brif", f"{s.get('tecili', 0)} təcili, {s.get('cavab', 0)} cavab gözləyən, {s.get('gorus', 0)} görüş",
                        {"tecili": s.get("tecili"), "cavab": s.get("cavab"), "gorus": s.get("gorus")}),
        "poct-komekcisi": ("brif", f"{s.get('cavab', 0)} cavab gözləyən, {qaralama} qaralama", {"cavab": s.get("cavab")}),
        "tapsiriq-izleyicisi": ("brif", f"{s.get('geciken', 0)} gecikən, {s.get('yaxinlasan', 0)} yaxınlaşan, "
                                        f"{s.get('yoxlama', 0)} yoxlama gözləyən",
                                {"geciken": s.get("geciken"), "yaxinlasan": s.get("yaxinlasan"), "yoxlama": s.get("yoxlama")}),
        "sektor-radari": ("radar", f"{len(rd.get('xeberler', []))} xəbər", None),
        "hesabatci": ("hesabat", hs.get("basliq") or "hələ hesabat yoxdur", None),
        "sened-oxucusu": ("sened", f"{sened} sənəd xülasəsi", None),
    }
    netice = []
    for ad, (qovluq, xulase, ss) in tanim.items():
        f = KOK / "agentler" / f"{ad}.md"
        if not f.exists():
            continue
        metn = f.read_text(encoding="utf-8")
        if not re.search(r"^Status:\s*aktiv", metn, re.M):
            continue
        son = br.get("vaxt") if qovluq == "brif" else vaxt(son_fayl(qovluq))
        k = {"ad": re.search(r"^#\s+(.*)", metn, re.M).group(1).strip(),
             "komanda": (re.search(r"^Komanda:\s*(\S+)", metn, re.M) or [None, ""])[1],
             "son_isleme": son, "xulase": xulase if son else "hələ işləməyib"}
        if ss:
            k["_saylar"] = ss
        netice.append(k)
    return netice


def seviyyeye_gore(br: dict, sev: str) -> dict:
    """Səhifə üçün: köməkçi sahələri çıxarılır; qisa — siyahılar çıxarılır, saylar qalır."""
    d = {k: v for k, v in br.items() if not k.startswith("_")}
    if sev == "qisa":
        for g in ("bolmeler", "tapsiriqlar"):
            d[g] = [{k: v for k, v in b.items() if k not in ("elementler",)} for b in d[g]]
    return d


# ---------------------------------------------------------------- əsas

def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(prog="ofis_ekrani.py")
    a.add_argument("--brif", action="store_true", help="səhər brifini qur (melumat.json + qeydler.json)")
    a = a.parse_args(argv)
    sev = seviyye()

    yeni_fayllar = {}
    if a.brif:
        mel = oxu_json(MELUMAT)
        if not mel:
            print(json.dumps({"ok": False, "xeta": "netice/brif/melumat.json yoxdur — əvvəlcə brif_melumat.py"}, ensure_ascii=False))
            return 2
        br = brif_qur(mel, oxu_json(QEYDLER, {}) or {})
        md = brif_md(br)
        bild = bildiris(br["saylar"])
        brif_fayli = KOK / mel.get("brif_fayli", f"netice/brif/{br['tarix']}.md")
        if brif_fayli.exists():
            brif_fayli = bos_ad(brif_fayli)
        br["fayl"] = brif_fayli.relative_to(KOK).as_posix()
        yeni_fayllar = {
            brif_fayli: md,
            bos_ad(NETICE / "poct" / f"{br['tarix']}-cavab-gozleyen.md"): cavab_md(br),
            bos_ad(NETICE / "tapsiriqlar" / f"{br['tarix']}.md"): tapsiriq_md(br),
        }
    else:
        br = oxu_json(SON_BRIF, {}) or {}
        md = bild = None

    rd, hs = radar(), hesabat(sev)
    kart = kartlar(br, rd, hs)
    tam = {"brif": br, "kartlar": kart}
    xetalar = yoxla(tam, md, bild)
    if xetalar:
        print(json.dumps({"ok": False, "xeta": "uyğunsuzluq — heç nə yazılmadı, səhifəni yeniləmə",
                          "tefsilat": xetalar}, ensure_ascii=False))
        return 2

    data = {"yenilendi": datetime.now().strftime("%Y-%m-%d %H:%M"), "seviyye": sev,
            "brif": seviyyeye_gore(br, sev) if br else {}, "radar": rd, "hesabat": hs,
            "kartlar": [{k: v for k, v in x.items() if not k.startswith("_")} for x in kart]}
    for f, metn in yeni_fayllar.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(metn, encoding="utf-8")
    if a.brif:
        SON_BRIF.write_text(json.dumps(br, ensure_ascii=False, indent=1), encoding="utf-8")
    CIXIS.parent.mkdir(parents=True, exist_ok=True)
    CIXIS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    cavab = {"ok": True, "seviyye": sev, "data": CIXIS.relative_to(KOK).as_posix()}
    if a.brif:
        cavab.update({"brif_fayli": br["fayl"], "bildiris": bild, "saylar": br["saylar"]})
    print(json.dumps(cavab, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
