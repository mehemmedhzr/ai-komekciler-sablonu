"""
Redmine qoşulması — tapşırıqları YALNIZ OXUYAN kiçik proqram.

Proqram yalnız GET sorğusu göndərir. Tapşırıq yaratmaq, dəyişmək, şərh yazmaq,
status dəyişmək, silmək kodu YOXDUR və yazılmamalıdır. `test_redmine.py` bunu yoxlayır.

Funksiyalar:
    aciq           aktiv tapşırıqlar
    gecikenler     son tarixi keçmiş aktiv tapşırıqlar
    yaxinlasanlar  son tarixi yaxınlaşan aktiv tapşırıqlar (standart: 3 gün)
    tapsiriq <id>  bir tapşırığın təfərrüatı
    heftelik       həftəlik hesabat üçün: həftədə görülən və davam edən tapşırıqlar, şöbələr üzrə
                   (şöbə Redmine strukturuna görə, struktur şöbə deyilsə — icraçıya görə; bilik/insanlar.md)
    strukturlar    bütün Redmine strukturları (layihələr), üst strukturu və tapşırıq sayı — məzmunsuz
                   (təhvil günü şöbə strukturlarını reyestrə yazmaq üçün)

Kimin tapşırıqları (--kim):
    men       mənə təyin edilənlər
    verdiyim  mənim yaratdığım, başqasına təyin edilənlər
    ikisi     hər ikisi (standart)

İşə salma:
    python texniki/redmine/redmine.py aciq [--kim men|verdiyim|ikisi]
    python texniki/redmine/redmine.py gecikenler [--kim ...]
    python texniki/redmine/redmine.py yaxinlasanlar [--gun 3] [--kim ...]
    python texniki/redmine/redmine.py tapsiriq <id>
    python texniki/redmine/redmine.py heftelik [--bas YYYY-MM-DD --son YYYY-MM-DD]   (standart: son cüməyə qədərki iş həftəsi)
    python texniki/redmine/redmine.py strukturlar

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
#   REDMINE_GORULEN_STATUSLAR=3,5     (həftəlik hesabatda "görülən iş": həll olunub və ya bağlanıb)
AKTIV_STATUSLAR_STANDART = "1,2,4"
RESOLVED_STANDART = "3"
AKTIV_STATUSLAR = {1, 2, 4}
RESOLVED = 3
GORULEN_STATUSLAR_STANDART = "3,5"
GORULEN_STATUSLAR = {3, 5}   # Resolved, Closed — həftəlik hesabatda "görülən" (REDMINE_GORULEN_STATUSLAR)
LAYIHE_STATUSLARI = "1|5|9"   # aktiv, bağlı, arxiv — bağlı layihələrin tapşırıqları da görünür
SEHIFE = 100          # bir sorğuda neçə tapşırıq
EN_COX = 20000        # ən çox neçə tapşırıq/layihə çəkilir (qoruyucu hədd; çatanda "kesildi": true)
KOHNE_GECIKME = 30    # bundan çox gecikən aktiv tapşırıqlar hesabatda/brifdə bir sətirdə (say + ən köhnəsi)
HEFTELIK_SIYAHI = 15  # həftəlik hesabatda hər şöbənin hər bölməsində ən çox neçə tapşırıq (qalanı sayla)
TANINMADI_SIYAHI = 20 # "tanınmadı" siyahısında ən çox neçə ad (ən çox tapşırığı olanlar; qalanı sayla)
TESVIR_HEDDI = 2000   # təfərrüatda təsvirin uzunluğu
SERH_SAYI = 3         # təfərrüatda son neçə şərh
SERH_HEDDI = 500


sys.path.insert(0, str(TEXNIKI))
import adlar  # noqa: E402  (ad və şöbə uyğunlaşdırması)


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
    global AKTIV_STATUSLAR, RESOLVED, GORULEN_STATUSLAR
    try:
        GORULEN_STATUSLAR = {int(x) for x in ayarlar.get("REDMINE_GORULEN_STATUSLAR", GORULEN_STATUSLAR_STANDART).split(",") if x.strip()}
        AKTIV_STATUSLAR = {int(x) for x in ayarlar.get("REDMINE_AKTIV_STATUSLAR", AKTIV_STATUSLAR_STANDART).split(",") if x.strip()}
        RESOLVED = int(ayarlar.get("REDMINE_HELL_STATUSU", RESOLVED_STANDART))
    except ValueError:
        raise RedmineXetasi("REDMINE_AKTIV_STATUSLAR / REDMINE_HELL_STATUSU / REDMINE_GORULEN_STATUSLAR yalnız rəqəm ola bilər.")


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

    def heftelik_tapsiriqlar(self, bas: str, son: str) -> tuple[list[dict], dict]:
        netice = []
        for t in self._t:
            st = t["status"]["id"]
            yen = (t.get("updated_on") or "")[:10]
            if st in AKTIV_STATUSLAR or (st in GORULEN_STATUSLAR and (not yen or bas <= yen <= son)):
                netice.append(t)
        return netice, {}

    def struktur_saylari(self) -> list[dict]:
        say = {}
        for t in self._t:
            d = say.setdefault(t["project"]["name"], {"struktur": t["project"]["name"], "ust_struktur": "",
                                                      "layihe": "aktiv", "cemi": 0, "aciq": 0})
            d["cemi"] += 1
            d["aciq"] += t["status"]["id"] in AKTIV_STATUSLAR | {RESOLVED}
        return list(say.values())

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
        self.kesildi = False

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

    def _sehifeler(self, yol: str, acar: str, parametrler: dict) -> list[dict]:
        """Bütün səhifələr. Server limiti kiçildə bilər (Redmine: ən çox 100) — növbəti offset
        göndərilən deyil, QAYIDAN elementlərin sayı ilə hesablanır; sıra id ilə sabitdir."""
        netice, offset = [], 0
        while True:
            d = self._oxu(yol, dict(parametrler, limit=SEHIFE, offset=offset, sort="id"))
            hisse = d.get(acar, [])
            netice += hisse
            offset += len(hisse)
            if not hisse or offset >= d.get("total_count", 0):
                return netice
            if len(netice) >= EN_COX:
                self.kesildi = True
                return netice

    def _hamisi(self, parametrler: dict) -> list[dict]:
        return self._sehifeler("/issues.json", "issues", parametrler)

    def _layiheler(self) -> list[dict]:
        return self._sehifeler("/projects.json", "projects", {"status": LAYIHE_STATUSLARI})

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

    def heftelik_tapsiriqlar(self, bas: str, son: str) -> tuple[list[dict], dict]:
        gorulen = self._hamisi({"status_id": "|".join(map(str, sorted(GORULEN_STATUSLAR))),
                                "updated_on": f"><{bas}|{son}"})
        davam = self._hamisi({"status_id": "|".join(map(str, sorted(AKTIV_STATUSLAR)))})
        ust = {p["name"]: p["parent"].get("name", "") for p in self._layiheler() if p.get("parent")}
        return gorulen + davam, ust

    def struktur_saylari(self) -> list[dict]:
        """Hər layihə (struktur) üçün yalnız say (alt layihələr daxil deyil).
        Sorğu sayı az olan yol seçilir: ya hər layihəyə 2 say sorğusu, ya bütün tapşırıqları səhifə-səhifə
        oxuyub saymaq (yalnız layihə və status sahəsinə baxılır)."""
        layiheler = self._layiheler()
        d = self._oxu("/issues.json", {"status_id": "*", "limit": SEHIFE})
        cemi, sehife = d.get("total_count", 0), max(1, int(d.get("limit") or SEHIFE))   # serverin real səhifəsi
        say = {p["id"]: {"cemi": 0, "aciq": 0} for p in layiheler}
        if 2 * len(layiheler) <= -(-cemi // sehife):
            for p in layiheler:
                for ad, st in (("cemi", "*"), ("aciq", "open")):
                    say[p["id"]][ad] = self._oxu("/issues.json", {"project_id": p["id"], "subproject_id": "!*",
                                                                  "status_id": st, "limit": 1}).get("total_count", 0)
        else:
            aciq_statuslar = AKTIV_STATUSLAR | {RESOLVED}
            for t in self._hamisi({"status_id": "*"}):
                x = say.setdefault(t["project"]["id"], {"cemi": 0, "aciq": 0})
                x["cemi"] += 1
                x["aciq"] += t["status"]["id"] in aciq_statuslar
        return [{"struktur": p["name"], "ust_struktur": (p.get("parent") or {}).get("name", ""),
                 "layihe": {1: "aktiv", 5: "bağlı", 9: "arxiv"}.get(p.get("status"), str(p.get("status"))),
                 **say[p["id"]]} for p in layiheler]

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


def hesabat_heftesi(bu_gun: date | None = None) -> tuple[str, str]:
    """Son cüməyə (bu gün cümədirsə — bu günə) qədərki iş həftəsi: bazar ertəsi..cümə."""
    bu_gun = bu_gun or date.today()
    cume = bu_gun - timedelta(days=(bu_gun.weekday() - 4) % 7)
    return (cume - timedelta(days=4)).isoformat(), cume.isoformat()


def k_heftelik(rd, a):
    bas, son = a.bas, a.son
    if not (bas and son):
        bas, son = hesabat_heftesi()
    try:
        # reyestr Redmine-ın öz rejiminə görə: test -> uydurma (insanlar-test.md), api -> yalnız bilik/insanlar.md
        r = adlar.Reyestr(a.reyestr or (adlar.TEST_REYESTR if rd.rejim == "test" else adlar.REYESTR))
    except FileNotFoundError as e:
        raise RedmineXetasi(str(e))
    xam, ust = rd.heftelik_tapsiriqlar(bas, son)
    sobeler, taninmadi, sobesiz, goruldu = {}, {}, 0, set()
    struktur_sobe, icraci_n = {}, {}          # minlərlə tapşırıqda eyni struktur/icraçı bir dəfə tanınır

    def tani(icraci):
        k = (icraci.get("name", ""), icraci.get("id"))
        if k not in icraci_n:
            icraci_n[k] = r.tani(k[0], redmine_id=k[1])
        return icraci_n[k]

    for t in xam:
        if t["id"] in goruldu:
            continue
        goruldu.add(t["id"])
        struktur = t.get("project", {}).get("name", "")
        # 1) struktur (və ya üst strukturu) reyestrdə şöbəyə bağlıdırsa — o şöbə
        if struktur not in struktur_sobe:
            struktur_sobe[struktur] = r.sobe_strukturdan(struktur, ust.get(struktur, ""))
        sobe, usul = struktur_sobe[struktur], "struktur"
        icraci = t.get("assigned_to") or {}
        if not sobe:
            # 2) struktur şöbə deyilsə — icraçının reyestrdəki şöbəsi; o da yoxdursa — departamentə aid deyil
            n = tani(icraci) if icraci else {"netice": "taninmadi"}
            sobe, usul = (r.sobe_qisa(n["sobe"]) if n["netice"] == "tanindi" and n["sobe"] else None), "icraci"
            if not sobe:
                sobesiz += 1
                continue
        elif icraci and tani(icraci)["netice"] != "tanindi":
            taninmadi[icraci.get("name", "")] = taninmadi.get(icraci.get("name", ""), 0) + 1
        d = yigcam(t, rd.unvan, rd.men_id)
        for x in ("nov", "url", "muellif"):
            d.pop(x, None)
        d["sobe_usulu"] = usul
        if ust.get(struktur):
            d["ust_struktur"] = ust[struktur]
        s = sobeler.setdefault(sobe, {"gorulen": [], "davam_eden": [], "kohne": []})
        if t["status"]["id"] in GORULEN_STATUSLAR:
            s["gorulen"].append(d)
        elif d.get("gun_qalib", 0) < -KOHNE_GECIKME:
            s["kohne"].append(d)
        else:
            s["davam_eden"].append(d)
    netice = {}
    for sobe, s in sobeler.items():
        for k in s.values():
            k.sort(key=lambda x: (x.get("son_tarix") or "9999", x["id"]))
        en = s["kohne"][0] if s["kohne"] else None
        netice[sobe] = {
            "gorulen_say": len(s["gorulen"]),
            "davam_eden_say": len(s["davam_eden"]),
            # 30 gündən çox gecikənlər — hesabatda bir sətir: say və ən köhnəsi
            "kohne_gecikenler": {"say": len(s["kohne"]),
                                 "en_kohne_gun": -en["gun_qalib"] if en else 0,
                                 "en_kohne": {"id": en["id"], "son_tarix": en["son_tarix"]} if en else None},
            "gorulen": s["gorulen"][:HEFTELIK_SIYAHI],
            "davam_eden": s["davam_eden"][:HEFTELIK_SIYAHI],
            "siyahidan_kenar": {"gorulen": max(0, len(s["gorulen"]) - HEFTELIK_SIYAHI),
                                "davam_eden": max(0, len(s["davam_eden"]) - HEFTELIK_SIYAHI)},
        }
    n = {"rejim": rd.rejim, "bas": bas, "son": son,
         "sobe_uzre_say": {k: {"gorulen": v["gorulen_say"], "davam_eden": v["davam_eden_say"],
                               "kohne_geciken": v["kohne_gecikenler"]["say"]} for k, v in netice.items()},
         "sobesiz_say": sobesiz,
         "taninmadi": [{"kime": k, "say": v} for k, v in
                       sorted(taninmadi.items(), key=lambda x: (-x[1], x[0]))[:TANINMADI_SIYAHI]],
         "kesildi": getattr(rd, "kesildi", False)}
    if len(taninmadi) > TANINMADI_SIYAHI:
        qalan = sorted(taninmadi.items(), key=lambda x: (-x[1], x[0]))[TANINMADI_SIYAHI:]
        n["taninmadi_daha"] = {"adam": len(qalan), "tapsiriq": sum(v for _, v in qalan)}
    if not a.yalniz_say:
        n["sobeler"] = netice
    return n


def k_strukturlar(rd, a):
    """Struktur adları və saylar — tapşırıqların mövzusu/təsviri/adamları göstərilmir.
    "sobe": reyestrə görə hazırda hansı şöbəyə bağlanır (reyestr Redmine rejiminə görə)."""
    try:
        r = adlar.Reyestr(a.reyestr or (adlar.TEST_REYESTR if rd.rejim == "test" else adlar.REYESTR))
    except FileNotFoundError:
        r = None
    siyahi = sorted(rd.struktur_saylari(), key=lambda x: (-x["cemi"], x["struktur"]))
    for x in siyahi:
        x["sobe"] = (r.sobe_strukturdan(x["struktur"], x["ust_struktur"]) if r else None) or ""
    return {"rejim": rd.rejim, "struktur_sayi": len(siyahi),
            "tapsiriq_cemi": sum(x["cemi"] for x in siyahi), "strukturlar": siyahi}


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
    s = alt.add_parser("heftelik", help="həftəlik hesabat üçün: görülən və davam edən, şöbələr üzrə")
    s.add_argument("--bas", help="YYYY-MM-DD (standart: hesabat həftəsinin bazar ertəsi)")
    s.add_argument("--son", help="YYYY-MM-DD (standart: son cümə)")
    s.add_argument("--reyestr", help="şəxslər reyestri (standart: test rejimində insanlar-test.md, api-də bilik/insanlar.md)")
    ortaq(s, kim=False); s.set_defaults(f=k_heftelik)
    s = alt.add_parser("strukturlar", help="bütün strukturlar və tapşırıq sayı (məzmunsuz)")
    s.add_argument("--reyestr", help="şəxslər reyestri (şöbə uyğunluğunu göstərmək üçün)")
    s.set_defaults(f=k_strukturlar)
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
