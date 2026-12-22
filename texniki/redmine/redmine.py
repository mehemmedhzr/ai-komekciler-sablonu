"""
Redmine qoşulması — tapşırıqları YALNIZ OXUYAN kiçik proqram.

Proqram yalnız GET sorğusu göndərir. Tapşırıq yaratmaq, dəyişmək, şərh yazmaq,
status dəyişmək, silmək kodu YOXDUR və yazılmamalıdır. `test_redmine.py` bunu yoxlayır.

Funksiyalar:
    aciq           aktiv tapşırıqlar
    gecikenler     son tarixi keçmiş aktiv tapşırıqlar
    yaxinlasanlar  son tarixi yaxınlaşan aktiv tapşırıqlar (standart: 3 gün)
    tapsiriq <id>  bir tapşırığın təfərrüatı

Kimin tapşırıqları (--kim):
    men       mənə təyin edilənlər
    verdiyim  mənim yaratdığım, başqasına təyin edilənlər
    ikisi     hər ikisi (standart)

İşə salma:
    python texniki/redmine/redmine.py aciq [--kim men|verdiyim|ikisi]
    python texniki/redmine/redmine.py gecikenler [--kim ...]
    python texniki/redmine/redmine.py yaxinlasanlar [--gun 3] [--kim ...]
    python texniki/redmine/redmine.py tapsiriq <id>

Sınaq üçün: --yalniz-say (tapşırıqların məzmunu göstərilmir, yalnız say və sahə adları).

Rejim: texniki/ qovluğundakı gizli ayar faylında REDMINE_REJIMI=test|api (fayl yoxdursa: test).
Sınaq üçün bir dəfəlik: --rejim api (ayar faylını dəyişmədən).
Redmine ünvanı ayar faylındakı REDMINE_URL-dən oxunur. API açarı Windows Credential Manager-dədir
(yazmaq üçün texniki/acari-yaz.bat). Nəticə həmişə yığcam JSON-dur.
"""

from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

TEXNIKI = Path(__file__).resolve().parent.parent
KOK = TEXNIKI.parent
AYAR_FAYLI = TEXNIKI / ".env"                         # sabit yol
TEST_TAPSIRIQLAR = TEXNIKI / "test-data" / "redmine" / "tapsiriqlar.json"

KEYRING_XIDMETI = "AiKomekciler-Redmine"                      # Windows Credential Manager-də qeydin adı
KEYRING_ISTIFADECI = "redmine-api-acari"

# Standart Redmine statusları: New=1, In Progress=2, Resolved=3, Feedback=4.
# Sizin Redmine-də ID-lər fərqlidirsə, ayar faylında dəyişin:
#   REDMINE_AKTIV_STATUSLAR=1,2,4     (aktiv sayılanlar)
#   REDMINE_HELL_STATUSU=3            (icra olunub, müdirin yoxlamasını gözləyir)
AKTIV_STATUSLAR_STANDART = "1,2,4"
RESOLVED_STANDART = "3"
AKTIV_STATUSLAR = {1, 2, 4}
RESOLVED = 3
SEHIFE = 100          # bir sorğuda neçə tapşırıq
EN_COX = 500          # ən çox neçə tapşırıq çəkilir
TESVIR_HEDDI = 2000   # təfərrüatda təsvirin uzunluğu
SERH_SAYI = 3         # təfərrüatda son neçə şərh
SERH_HEDDI = 500


class RedmineXetasi(Exception):
    pass


# ---------------------------------------------------------------- ayarlar

def ayarlari_oxu() -> dict:
    ayarlar = {}
    if not AYAR_FAYLI.exists():
        return ayarlar
    for setir in AYAR_FAYLI.read_text(encoding="utf-8-sig").splitlines():
        setir = setir.strip()
        if not setir or setir.startswith("#") or "=" not in setir:
            continue
        a, d = setir.split("=", 1)
        ayarlar[a.strip()] = d.strip().strip('"').strip("'")
    return ayarlar


def redmine_unvani(ayarlar: dict) -> str:
    """Ayar faylındakı REDMINE_URL (məs. https://redmine.<qurum>.<domen>)."""
    u = ayarlar.get("REDMINE_URL", "").strip()
    if not re.match(r"https?://\S+$", u):
        raise RedmineXetasi("Ayar faylında REDMINE_URL yoxdur və ya səhvdir (nümunə: texniki/.env.example).")
    return u.rstrip("/")


def statuslari_qur(ayarlar: dict) -> None:
    global AKTIV_STATUSLAR, RESOLVED
    try:
        AKTIV_STATUSLAR = {int(x) for x in ayarlar.get("REDMINE_AKTIV_STATUSLAR", AKTIV_STATUSLAR_STANDART).split(",") if x.strip()}
        RESOLVED = int(ayarlar.get("REDMINE_HELL_STATUSU", RESOLVED_STANDART))
    except ValueError:
        raise RedmineXetasi("REDMINE_AKTIV_STATUSLAR / REDMINE_HELL_STATUSU yalnız rəqəm ola bilər.")


def acari_al() -> str:
    try:
        import keyring
    except ImportError:
        raise RedmineXetasi("keyring quraşdırılmayıb: texniki/qurasdir-paketler.bat")
    acar = keyring.get_password(KEYRING_XIDMETI, KEYRING_ISTIFADECI)
    if not acar:
        raise RedmineXetasi("Redmine API açarı Windows Credential Manager-də tapılmadı. "
                       "texniki/acari-yaz.bat faylını işə salın (açarı sahibi özü yazır).")
    return acar


# ---------------------------------------------------------------- test rejimi

def _nisbi_gun(deyer):
    """'-3g', '+2g', 'bugun' və ya 'YYYY-MM-DD' -> 'YYYY-MM-DD'."""
    if not deyer:
        return deyer
    if deyer == "bugun":
        return date.today().isoformat()
    m = re.fullmatch(r"([+-]\d+)g", deyer)
    if m:
        return (date.today() + timedelta(days=int(m.group(1)))).isoformat()
    return deyer


class TestRedmine:
    """texniki/test-data/rd/tapsiriqlar.json — Redmine API formatında nümunə məlumat."""

    rejim = "test"

    def __init__(self):
        if not TEST_TAPSIRIQLAR.exists():
            raise RedmineXetasi(f"Test məlumatı tapılmadı: {TEST_TAPSIRIQLAR}")
        melumat = json.loads(TEST_TAPSIRIQLAR.read_text(encoding="utf-8"))
        self.men_id = melumat["men_id"]
        self.unvan = melumat.get("unvan", "https://redmine.numune.test")
        self._t = []
        for t in melumat["issues"]:
            t = dict(t)
            for s in ("start_date", "due_date", "created_on", "updated_on"):
                if s in t:
                    t[s] = _nisbi_gun(t[s])
            self._t.append(t)

    def aciq_tapsiriqlar(self, kim: str) -> list[dict]:
        netice = []
        for t in self._t:
            if t["status"]["id"] not in AKTIV_STATUSLAR:
                continue
            menim = t.get("assigned_to", {}).get("id") == self.men_id
            verdiyim = t["author"]["id"] == self.men_id and not menim
            if (kim in ("men", "ikisi") and menim) or (kim in ("verdiyim", "ikisi") and verdiyim):
                netice.append(t)
        return netice

    def yoxlama_gozleyenler(self) -> list[dict]:
        return [t for t in self._t if t["status"]["id"] == RESOLVED and t["author"]["id"] == self.men_id
                and t.get("assigned_to", {}).get("id") != self.men_id]

    def tapsiriq(self, tid: int) -> dict:
        for t in self._t:
            if t["id"] == tid:
                return t
        raise RedmineXetasi(f"Tapşırıq tapılmadı: {tid}")


# ---------------------------------------------------------------- API rejimi (yalnız GET)

class ApiRedmine:
    rejim = "api"

    def __init__(self, ayarlar: dict):
        self.unvan = redmine_unvani(ayarlar)
        self._acar = acari_al()
        self._ssl = None
        if ayarlar.get("REDMINE_SSL_YOXLA", "beli").lower() in ("xeyr", "no", "false", "0"):
            self._ssl = ssl.create_default_context()
            self._ssl.check_hostname = False
            self._ssl.verify_mode = ssl.CERT_NONE
        self.men_id = self._oxu("/users/current.json")["user"]["id"]

    def _oxu(self, yol: str, parametrler: dict | None = None) -> dict:
        """Yeganə şəbəkə funksiyası: YALNIZ GET."""
        url = self.unvan + yol
        if parametrler:
            url += "?" + urllib.parse.urlencode(parametrler)
        sorgu = urllib.request.Request(url, headers={"X-Redmine-API-Key": self._acar,
                                                      "Accept": "application/json"})
        if sorgu.get_method() != "GET":           # əlavə qoruma
            raise RedmineXetasi("Yalnız GET sorğusu icazəlidir.")
        try:
            with urllib.request.urlopen(sorgu, timeout=30, context=self._ssl) as cavab:
                return json.loads(cavab.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            izah = {401: "API açarı səhv və ya REST API bağlıdır",
                    403: "bu məlumata icazə yoxdur",
                    404: "tapılmadı"}.get(e.code, "server xətası")
            raise RedmineXetasi(f"Redmine {e.code}: {izah}")
        except urllib.error.URLError as e:
            sebeb = str(e.reason)
            if "CERTIFICATE_VERIFY_FAILED" in sebeb:
                raise RedmineXetasi("SSL: serverin sertifikatı tanınmır. Müvəqqəti həll: REDMINE_SSL_YOXLA=xeyr")
            raise RedmineXetasi(f"Redmine-a qoşulmaq olmadı: {sebeb}")

    def _hamisi(self, parametrler: dict) -> list[dict]:
        netice, offset = [], 0
        while offset < EN_COX:
            p = dict(parametrler, limit=SEHIFE, offset=offset)
            d = self._oxu("/issues.json", p)
            netice += d.get("issues", [])
            offset += SEHIFE
            if offset >= d.get("total_count", 0):
                break
        return netice

    def aciq_tapsiriqlar(self, kim: str) -> list[dict]:
        netice = []
        if kim in ("men", "ikisi"):
            netice += self._hamisi({"assigned_to_id": "me", "status_id": "open"})
        if kim in ("verdiyim", "ikisi"):
            for t in self._hamisi({"author_id": "me", "status_id": "open"}):
                if t.get("assigned_to", {}).get("id") != self.men_id:
                    netice.append(t)
        return [t for t in netice if t["status"]["id"] in AKTIV_STATUSLAR]

    def yoxlama_gozleyenler(self) -> list[dict]:
        return [t for t in self._hamisi({"author_id": "me", "status_id": RESOLVED})
                if t.get("assigned_to", {}).get("id") != self.men_id]

    def tapsiriq(self, tid: int) -> dict:
        return self._oxu(f"/issues/{int(tid)}.json", {"include": "journals"})["issue"]


# ---------------------------------------------------------------- nəticə

def qisalt(metn: str, n: int) -> str:
    metn = re.sub(r"\s+", " ", metn or "").strip()
    return metn if len(metn) <= n else metn[:n].rstrip() + "…"


def yigcam(t: dict, unvan: str, men_id: int) -> dict:
    d = {
        "id": t["id"],
        "movzu": t.get("subject", ""),
        "struktur": t.get("project", {}).get("name", ""),
        "status": t["status"]["name"],
        "kime": t.get("assigned_to", {}).get("name", ""),
        "muellif": t.get("author", {}).get("name", ""),
        "son_tarix": t.get("due_date"),
        "hazirliq": t.get("done_ratio", 0),
        "nov": "menim" if t.get("assigned_to", {}).get("id") == men_id else "verdiyim",
        "url": f"{unvan}/issues/{t['id']}",
    }
    if d["son_tarix"]:
        d["gun_qalib"] = (date.fromisoformat(d["son_tarix"]) - date.today()).days
    return d


def cavab(rd, siyahi: list[dict], a, **elave) -> dict:
    siyahi = sorted(siyahi, key=lambda x: (x.get("son_tarix") or "9999", x["id"]))
    n = {"rejim": rd.rejim, "kim": a.kim, **elave, "say": len(siyahi)}
    if a.yalniz_say:
        n["sahe_adlari"] = sorted(siyahi[0].keys()) if siyahi else []
        n["son_tarixi_olan"] = sum(1 for x in siyahi if x.get("son_tarix"))
        n["nov_uzre"] = {k: sum(1 for x in siyahi if x["nov"] == k) for k in ("menim", "verdiyim")}
    else:
        n["tapsiriqlar"] = siyahi
    return n


def k_aciq(rd, a):
    s = [yigcam(t, rd.unvan, rd.men_id) for t in rd.aciq_tapsiriqlar(a.kim)]
    n = cavab(rd, s, a, son_tarixsiz=sum(1 for x in s if not x["son_tarix"]))
    if a.kim in ("verdiyim", "ikisi"):
        y = sorted((yigcam(t, rd.unvan, rd.men_id) for t in rd.yoxlama_gozleyenler()), key=lambda x: x["id"])
        n["yoxlamani_gozleyen_say"] = len(y)
        if not a.yalniz_say:
            n["yoxlamani_gozleyen"] = y
    return n


def k_gecikenler(rd, a):
    s = [yigcam(t, rd.unvan, rd.men_id) for t in rd.aciq_tapsiriqlar(a.kim)]
    return cavab(rd, [x for x in s if x.get("gun_qalib", 0) < 0], a)


def k_yaxinlasanlar(rd, a):
    s = [yigcam(t, rd.unvan, rd.men_id) for t in rd.aciq_tapsiriqlar(a.kim)]
    return cavab(rd, [x for x in s if "gun_qalib" in x and 0 <= x["gun_qalib"] <= a.gun], a, gun=a.gun)


def k_tapsiriq(rd, a):
    t = rd.tapsiriq(a.id)
    d = yigcam(t, rd.unvan, rd.men_id)
    serhler = [j for j in t.get("journals", []) if (j.get("notes") or "").strip()]
    if a.yalniz_say:
        return {"rejim": rd.rejim, "sahe_adlari": sorted(d.keys()) + ["tesvir", "son_serhler"],
                "tesvir_uzunlugu": len(t.get("description") or ""), "serh_sayi": len(serhler)}
    d["baslanib"] = t.get("start_date")
    d["tesvir"] = qisalt(t.get("description", ""), TESVIR_HEDDI)
    d["son_serhler"] = [{"kim": j.get("user", {}).get("name", ""), "tarix": (j.get("created_on") or "")[:10],
                         "metn": qisalt(j["notes"], SERH_HEDDI)} for j in serhler[-SERH_SAYI:]]
    return {"rejim": rd.rejim, "tapsiriq": d}


def parser_qur() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="redmine.py", description="Redmine: yalnız oxumaq.")
    ap.add_argument("--rejim", choices=["test", "api"], help="ayar faylındakı REDMINE_REJIMI-ni bir dəfəlik əvəz edir")
    alt = ap.add_subparsers(dest="komanda", required=True)

    def ortaq(s, kim=True):
        if kim:
            s.add_argument("--kim", choices=["men", "verdiyim", "ikisi"], default="ikisi")
        s.add_argument("--yalniz-say", action="store_true", help="məzmun yox, yalnız say və sahə adları")

    s = alt.add_parser("aciq", help="aktiv tapşırıqlar"); ortaq(s); s.set_defaults(f=k_aciq)
    s = alt.add_parser("gecikenler", help="son tarixi keçmiş"); ortaq(s); s.set_defaults(f=k_gecikenler)
    s = alt.add_parser("yaxinlasanlar", help="son tarixi yaxınlaşan")
    ortaq(s); s.add_argument("--gun", type=int, default=3); s.set_defaults(f=k_yaxinlasanlar)
    s = alt.add_parser("tapsiriq", help="bir tapşırığın təfərrüatı")
    s.add_argument("id", type=int); ortaq(s, kim=False); s.set_defaults(f=k_tapsiriq)
    return ap


def redmine_ac(rejim_secimi: str | None):
    ayarlar = ayarlari_oxu()
    statuslari_qur(ayarlar)
    rejim = (rejim_secimi or ayarlar.get("REDMINE_REJIMI", "test")).lower()
    if rejim == "api":
        return ApiRedmine(ayarlar)
    if rejim == "test":
        return TestRedmine()
    raise RedmineXetasi(f"REDMINE_REJIMI yalnız 'test' və ya 'api' ola bilər, indi: {rejim}")


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = parser_qur().parse_args(argv)
    try:
        print(json.dumps(a.f(redmine_ac(a.rejim), a), ensure_ascii=False, indent=1))
        return 0
    except RedmineXetasi as e:
        print(json.dumps({"xeta": str(e)}, ensure_ascii=False))
        return 1
    except Exception as e:  # açarı göstərmədən
        print(json.dumps({"xeta": f"{type(e).__name__}: {qisalt(str(e), 300)}"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
