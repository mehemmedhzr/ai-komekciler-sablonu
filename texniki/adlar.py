"""
Ad uyğunlaşdırma — eyni şəxsi istənilən yazılışda tanıyır (yalnız oxuyur, şəbəkə yoxdur).

    python texniki/adlar.py tani "Hesenxanli Senan" "Kamal" ...
    python texniki/adlar.py tani --mail ad.soyad@numune.test
    python texniki/adlar.py tani --redmine-id 17
    python texniki/adlar.py reyestr              # reyestrdəki şəxslər və şöbələr (yığcam)

Reyestr mənbənin rejiminə görə seçilir (iki reyestr heç vaxt birləşdirilmir):
  --menbe poct (standart): POCT_REJIMI=test -> texniki/test-data/insanlar-test.md (uydurma şəxslər);
                           POCT_REJIMI=ews  -> yalnız bilik/insanlar.md (real; git-ə düşmür).
  --menbe redmine: REDMINE_REJIMI=test -> insanlar-test.md; api -> bilik/insanlar.md.
  --menbe portal:  bilik/portallar.md-də "**Rejim:** test" (və ya fayl yoxdur) -> insanlar-test.md;
                   brauzer -> bilik/insanlar.md.
Poçt və Redmine rejimi poct.py-nin ayar oxuyucusu ilə götürülür (ayar faylı yoxdursa: test).
Başqa fayl üçün: --reyestr <yol> (testlər üçün).

Tanıma ardıcıllığı:
  1. mail ünvanı (reyestrdəki "Mail" sütunu)
  2. Redmine istifadəçi id-si
  3. reyestrdəki ad variantları (düzgün yazılış, portal və Redmine görünüşü, "Ad variantları")
  4. yalnız reyestrdəki şəxslər arasında ad uyğunlaşdırması:
     ad və soyad (sıra fərq etmir) girişdə olmalıdır; ata adı, "oğlu/qızı", "bəy/xanım/müəllim" nəzərə alınmır.
Heç kimə uyğun gəlməyən və ya bir neçə nəfərə uyğun gələn ad -> "taninmadi".
"Tanınmadı" heç vaxt "hesabat verməyib" demək deyil — bunu çağıran köməkçi ayrıca göstərir.

Hərf qaydası (böyük-kiçik fərq etmir): ə/a→e, ş/sh→s, ç/ch→c, x/kh→x, ğ/gh→g, ı/i→i, ö→o, ü→u, q→g, j→c;
təkrarlanan hərflər birləşdirilir (Səttar = Sattar = Settar = Setar).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
REYESTR = KOK / "bilik" / "insanlar.md"                          # real (git-ə düşmür)
TEST_REYESTR = KOK / "texniki" / "test-data" / "insanlar-test.md"  # uydurma (test maillərinin şəxsləri)
PORTALLAR = KOK / "bilik" / "portallar.md"
MENBE_ACARI = {"poct": ("POCT_REJIMI", "test"), "redmine": ("REDMINE_REJIMI", "test"),
               "portal": ("PORTAL_REJIMI", "test")}


def _ayarlar() -> dict:
    """Rejim açarları üçün poct.py-nin mövcud ayar oxuyucusu (yeni oxuyucu yazılmır)."""
    sys.path.insert(0, str(KOK / "texniki" / "poct"))
    import poct  # noqa: E402  (yalnız ayarlari_oxu; şəbəkə qoşulmur)
    return dict(poct.ayarlari_oxu(), PORTAL_REJIMI=_portal_rejimi())


def _portal_rejimi() -> str:
    """bilik/portallar.md-dəki ilk "**Rejim:** ..." dəyəri; fayl və ya sətir yoxdursa — test."""
    if PORTALLAR.exists():
        m = re.search(r"\*\*Rejim:\*\*\s*([\w-]+)", PORTALLAR.read_text(encoding="utf-8"))
        if m:
            return m.group(1).lower()
    return "test"


def test_rejimidir(menbe: str = "poct", ayarlar: dict | None = None) -> bool:
    """Mənbə test rejimindədirmi? poct: POCT_REJIMI=test; redmine: REDMINE_REJIMI=test; portal: Rejim: test."""
    if menbe not in MENBE_ACARI:
        raise ValueError(f"naməlum mənbə: {menbe} (poct, redmine, portal)")
    acar, standart = MENBE_ACARI[menbe]
    ayarlar = _ayarlar() if ayarlar is None else ayarlar
    return str(ayarlar.get(acar, standart)).strip().lower() == "test"


def reyestr_yolu(menbe: str = "poct", ayarlar: dict | None = None) -> Path:
    """Mənbənin rejiminə uyğun YEGANƏ reyestr: test -> insanlar-test.md, əks halda bilik/insanlar.md."""
    return TEST_REYESTR if test_rejimidir(menbe, ayarlar) else REYESTR

DOLDURULACAQ = re.compile(r"^\s*\[?\s*DOLDURULACAQ", re.I)
MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

_IKI_HERF = [("sh", "s"), ("ch", "c"), ("kh", "x"), ("gh", "g")]
_HERF = str.maketrans({"ə": "e", "a": "e", "ä": "e", "ş": "s", "ç": "c", "ğ": "g", "ı": "i",
                       "ö": "o", "ü": "u", "q": "g", "j": "c", "y": "y"})


def iskelet(soz: str) -> str:
    """Bir sözün müqayisə forması: 'Həsənxanlı' == 'Hasankhanli' == 'Hesenxanli' -> 'hesenxenli'."""
    s = soz.replace("İ", "i").replace("I", "i").lower().replace("\u0307", "")
    for a, b in _IKI_HERF:
        s = s.replace(a, b)
    s = s.translate(_HERF)
    s = re.sub(r"[^a-z]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


_ATA = {iskelet(x) for x in ("oğlu", "oglu", "ogly", "oğlı", "qızı", "qizi", "gizi", "kyzy", "kizi")}
_MURACIET = {iskelet(x) for x in ("bəy", "bey", "xanım", "xanim", "khanim", "müəllim", "muellim",
                                   "cənab", "cenab", "hörmətli", "hormetli")}


def sozler(ad: str) -> list[str]:
    """Adı müqayisə sözlərinə bölür; ata adı (oğlu/qızı-dan əvvəlki söz) və müraciət sözləri atılır."""
    ad = MAIL.sub(" ", ad or "")
    xam = [iskelet(x) for x in re.split(r"[\s,.;:_()<>\"'/|-]+", ad) if x.strip()]
    xam = [x for x in xam if x]
    netice = []
    for i, s in enumerate(xam):
        if s in _MURACIET:
            continue
        if s in _ATA:
            if netice and i > 0 and netice[-1] == xam[i - 1]:
                netice.pop()                      # oğlu/qızı-dan əvvəlki söz — ata adıdır
            continue
        netice.append(s)
    return netice


# ---------------------------------------------------------------- reyestr

def _xana(x: str) -> str:
    x = x.strip().strip("`").strip()
    return "" if not x or x in ("—", "-") or DOLDURULACAQ.match(x) else x


def _cedvel(metn: str, basliq: str | None = None) -> list[dict]:
    """'## <basliq>' bölməsindəki (basliq yoxdursa — mətndəki) ilk markdown cədvəlini [{sütun: dəyər}] kimi qaytarır."""
    if basliq:
        m = re.search(rf"^##\s+{re.escape(basliq)}\b.*?(?=^##\s|\Z)", metn, re.S | re.M)
        if not m:
            return []
        metn = m.group(0)
    setirler = []
    for s in metn.splitlines():
        if s.strip().startswith("|"):
            setirler.append(s)
        elif setirler:
            break
    if len(setirler) < 2:
        return []
    sutun = [c.strip() for c in setirler[0].strip().strip("|").split("|")]
    netice = []
    for s in setirler[2:]:
        xanalar = [c for c in s.strip().strip("|").split("|")]
        netice.append({sutun[i]: _xana(xanalar[i]) if i < len(xanalar) else "" for i in range(len(sutun))})
    return netice


def _sutun(setir: dict, *adlar: str) -> str:
    for k, v in setir.items():
        if any(k.lower().startswith(a.lower()) for a in adlar):
            return v
    return ""


class Reyestr:
    def __init__(self, fayl: Path | str | None = None, menbe: str = "poct", ayarlar: dict | None = None):
        self.fayl = Path(fayl) if fayl else reyestr_yolu(menbe, ayarlar)
        self.test = self.fayl.resolve() == TEST_REYESTR.resolve()
        if not self.fayl.exists():
            raise FileNotFoundError(f"Reyestr tapılmadı: {self.fayl} (nümunə: bilik/insanlar.example.md)")
        metn = self.fayl.read_text(encoding="utf-8")
        self.sexsler = []
        for s in _cedvel(metn, "Şəxslər"):
            ad = _sutun(s, "Ad (düzgün", "Ad,", "Ad ")
            if not ad:
                continue
            redmine_id = re.sub(r"\D", "", _sutun(s, "Redmine id"))
            variantlar = [ad, _sutun(s, "Portal"), _sutun(s, "Redmine-da", "Redmine görünüşü")]
            variantlar += [v.strip() for v in _sutun(s, "Ad variant").split(";")]
            p = {"ad": ad, "rol": _sutun(s, "Rol"), "sobe": _sutun(s, "Şöbə"),
                 "mail": _sutun(s, "Mail").lower(), "redmine_id": int(redmine_id) if redmine_id else None,
                 "variantlar": [v for v in dict.fromkeys(variantlar) if v]}
            sz = sozler(ad)
            p["_ad"], p["_soyad"] = (sz[0], sz[-1]) if len(sz) >= 2 else (None, None)
            p["_variant"] = {frozenset(sozler(v)) for v in p["variantlar"] if sozler(v)}
            self.sexsler.append(p)
        self.sobeler = []
        for s in _cedvel(metn, "Şöbələr"):
            ad = _sutun(s, "Şöbə")
            if ad:
                self.sobeler.append({"sobe": ad, "qisa": _sutun(s, "Qısa") or ad, "mudir": _sutun(s, "Müdir"),
                                     "hesabat": _sutun(s, "Hesabat necə", "Hesabat mənbə"),
                                     "vaxt": _sutun(s, "Hesabat vaxt"), "redmine_struktur": _sutun(s, "Redmine struktur")})

    # -------------------------------------------------------- tanıma
    @staticmethod
    def _cixis(p: dict, usul: str, giris: str) -> dict:
        return {"giris": giris, "netice": "tanindi", "ad": p["ad"], "sobe": p["sobe"], "rol": p["rol"],
                "mail": p["mail"] or None, "redmine_id": p["redmine_id"], "usul": usul}

    def tani(self, giris: str | None = None, mail: str | None = None, redmine_id: int | str | None = None) -> dict:
        giris = (giris or "").strip()
        etiket = giris or mail or (f"redmine:{redmine_id}" if redmine_id not in (None, "") else "")
        # 1. mail ünvanı (ayrıca verilən və ya adın içindəki <...>)
        unvanlar = [mail] if mail else []
        unvanlar += MAIL.findall(giris)
        for u in unvanlar:
            for p in self.sexsler:
                if p["mail"] and p["mail"] == u.strip().lower():
                    return self._cixis(p, "mail", etiket)
        # 2. Redmine istifadəçi id-si
        if redmine_id not in (None, ""):
            try:
                n = int(str(redmine_id).strip())
            except ValueError:
                n = None
            for p in self.sexsler:
                if n is not None and p["redmine_id"] == n:
                    return self._cixis(p, "redmine_id", etiket)
        sz = sozler(giris)
        if not sz:
            return {"giris": etiket, "netice": "taninmadi", "sebeb": "ad yoxdur və mail/Redmine id reyestrdə tapılmadı"}
        # 3. reyestrdəki variantlar (söz dəsti tam eyni)
        dest = frozenset(sz)
        uygun = [p for p in self.sexsler if dest in p["_variant"]]
        if len(uygun) == 1:
            return self._cixis(uygun[0], "variant", etiket)
        # 4. ad uyğunlaşdırması: ad və soyad girişdə var (sıra fərq etmir)
        if not uygun:
            uygun = [p for p in self.sexsler if p["_ad"] and p["_ad"] in dest and p["_soyad"] in dest]
        if len(uygun) == 1:
            return self._cixis(uygun[0], "ad", etiket)
        if len(uygun) > 1:
            return {"giris": etiket, "netice": "taninmadi",
                    "sebeb": "bir neçə nəfərə uyğundur: " + ", ".join(p["ad"] for p in uygun)}
        yarim = [p["ad"] for p in self.sexsler if p["_ad"] in dest or p["_soyad"] in dest]
        if yarim and len(dest) < 2:
            return {"giris": etiket, "netice": "taninmadi",
                    "sebeb": "tam ad deyil (ad və soyad lazımdır); ola bilər: " + ", ".join(yarim)}
        if yarim:
            return {"giris": etiket, "netice": "taninmadi",
                    "sebeb": "reyestrdə yoxdur (ad və ya soyadı oxşayan: " + ", ".join(yarim) + ")"}
        return {"giris": etiket, "netice": "taninmadi", "sebeb": "reyestrdə heç kimə uyğun deyil"}

    # -------------------------------------------------------- şöbə
    def sobe_strukturdan(self, *strukturlar: str) -> str | None:
        """Redmine strukturunun (və ya üst strukturunun) adına görə şöbənin qısa adı."""
        for st in strukturlar:
            if not st:
                continue
            a = " ".join(sozler(st))
            for s in self.sobeler:
                for x in (s["redmine_struktur"], s["sobe"], s["qisa"]):
                    if x and " ".join(sozler(x)) == a:
                        return s["qisa"]
        return None

    def sobe_qisa(self, sobe: str) -> str:
        a = " ".join(sozler(sobe))
        for s in self.sobeler:
            if a in (" ".join(sozler(s["sobe"])), " ".join(sozler(s["qisa"]))):
                return s["qisa"]
        return sobe

    def yigcam(self) -> dict:
        return {"sexsler": [{k: p[k] for k in ("ad", "rol", "sobe", "mail", "redmine_id")} for p in self.sexsler],
                "sobeler": self.sobeler}


# ---------------------------------------------------------------- komanda xətti

def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="adlar.py", description="Ad uyğunlaşdırma (yalnız oxuyur).")
    ap.add_argument("--reyestr", help="reyestr faylı (standart: mənbənin rejiminə görə)")
    ap.add_argument("--menbe", choices=sorted(MENBE_ACARI), default="poct",
                    help="adların mənbəyi: poct (standart), redmine, portal — reyestri rejimə görə seçir")
    alt = ap.add_subparsers(dest="komanda", required=True)
    t = alt.add_parser("tani", help="adları reyestrə görə tanı")
    t.add_argument("adlar", nargs="*")
    t.add_argument("--mail")
    t.add_argument("--redmine-id")
    alt.add_parser("reyestr", help="reyestrin yığcam siyahısı")
    a = ap.parse_args(argv)
    try:
        r = Reyestr(a.reyestr, menbe=a.menbe)
    except FileNotFoundError as e:
        print(json.dumps({"xeta": str(e)}, ensure_ascii=False))
        return 1
    if a.komanda == "reyestr":
        n = {"reyestr": "test" if r.test else "real", **r.yigcam()}
    else:
        n = [r.tani(x) for x in a.adlar]
        if a.mail or a.redmine_id:
            n.append(r.tani(None, mail=a.mail, redmine_id=a.redmine_id))
        n = {"reyestr": "test" if r.test else "real", "tanindi": [x for x in n if x["netice"] == "tanindi"],
             "taninmadi": [x for x in n if x["netice"] != "tanindi"]}
    print(json.dumps(n, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
