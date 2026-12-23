"""
Poçt qoşulması — Exchange poçt qutusunu OXUYAN və QARALAMA yaradan kiçik proqram.

Bu proqramda YALNIZ 5 funksiya var:
    yeni       yeni mailləri siyahıla (kimdən, mövzu, tarix, ilk sətirlər)
    oxu        bir maili tam oxu
    cavabsiz   cavabsız qalan mailləri tap
    teqvim     təqvimi oxu
    qaralama   qaralama yarat (Qaralamalar qovluğunda saxlanır, GÖNDƏRİLMİR)

Göndərmə, silmə, köçürmə, oxunmuş kimi işarələmə funksiyası YOXDUR və yazılmamalıdır.
`test_poct.py` bunu yoxlayır.

İşə salma:
    python texniki/poct/poct.py yeni
    python texniki/poct/poct.py yeni --hamisi
    python texniki/poct/poct.py oxu <id>
    python texniki/poct/poct.py cavabsiz [--gun 2]
    python texniki/poct/poct.py teqvim [--tarix YYYY-MM-DD] [--gun-sayi 1]
    python texniki/poct/poct.py qaralama --cavab <id> --fayl <metn-fayli>
    python texniki/poct/poct.py qaralama --kime <unvan> --movzu "<mövzu>" --fayl <metn-fayli>

Ayarlar texniki/ qovluğundakı gizli ayar faylından (adı: nöqtə + env) oxunur — yolu sabitdir,
komandada göstərmək lazım deyil. Fayl yoxdursa, proqram test rejimində işləyir.
Şifrə ayar faylında DEYİL: Windows Credential Manager-dədir (keyring; yazmaq üçün texniki/sifreni-yaz.bat).

Sınaq üçün əlavə seçimlər:
    yeni / cavabsiz:  --limit N  --yalniz-basliq  (mailin mətnini göstərmir)
    qaralama:         --kime ozum                 (poçt qutusunun öz ünvanına)
Nəticə həmişə yığcam JSON-dur.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------- yollar

TEXNIKI = Path(__file__).resolve().parent.parent          # <layihə>/texniki
KOK = TEXNIKI.parent                                       # <layihə qovluğu>
AYAR_FAYLI = TEXNIKI / ".env"                              # sabit yol
TEST_MAILLER = TEXNIKI / "test-data" / "mailler"
TEST_TEQVIM = TEXNIKI / "test-data" / "teqvim.json"
TEST_QARALAMALAR = TEXNIKI / "test-data" / "qaralamalar"
VEZZIYET = KOK / "vezziyet" / "poct.json"                  # son yoxlama vaxtı, qısa id-lər

ILK_SETIR_UZUNLUGU = 240      # siyahıda mailin neçə simvolu göstərilir
TAM_MAIL_HEDDI = 12000        # "oxu" komandasında ən çox neçə simvol
SIYAHI_HEDDI = 60             # bir dəfədə ən çox neçə mail
CAVABSIZ_GERI_GUN = 14        # cavabsızlar neçə gün geriyə axtarılır
CAVABSIZ_BAXIS_HEDDI = 300    # cavabsızları axtararkən ən çox neçə mailə baxılır


# ---------------------------------------------------------------- köməkçi funksiyalar

class PoctXetasi(Exception):
    pass


def ayarlari_oxu() -> dict:
    """Sadə AÇAR=DƏYƏR faylı. Fayl yoxdursa boş lüğət."""
    ayarlar = {}
    if not AYAR_FAYLI.exists():
        return ayarlar
    for setir in AYAR_FAYLI.read_text(encoding="utf-8-sig").splitlines():
        setir = setir.strip()
        if not setir or setir.startswith("#") or "=" not in setir:
            continue
        acar, deyer = setir.split("=", 1)
        ayarlar[acar.strip()] = deyer.strip().strip('"').strip("'")
    return ayarlar


KEYRING_XIDMETI = "AiKomekciler-Exchange"   # Windows Credential Manager-də qeydin adı


def sifreni_al(istifadeci: str) -> str:
    """Şifrə ayar faylında DEYİL, Windows Credential Manager-dədir (texniki/sifreni-yaz.bat yazır)."""
    try:
        import keyring
    except ImportError:
        raise PoctXetasi("keyring quraşdırılmayıb: texniki/qurasdir-paketler.bat")
    sifre = keyring.get_password(KEYRING_XIDMETI, istifadeci)
    if not sifre:
        raise PoctXetasi("Şifrə Windows Credential Manager-də tapılmadı. "
                         "texniki/sifreni-yaz.bat faylını işə salın (şifrəni sahibi özü yazır).")
    return sifre


def vezziyyeti_oxu() -> dict:
    if VEZZIYET.exists():
        try:
            return json.loads(VEZZIYET.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def vezziyyeti_yaz(v: dict) -> None:
    VEZZIYET.parent.mkdir(parents=True, exist_ok=True)
    VEZZIYET.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")


def qisalt(metn: str, uzunluq: int) -> str:
    metn = re.sub(r"\s+", " ", metn or "").strip()
    return metn if len(metn) <= uzunluq else metn[:uzunluq].rstrip() + "…"


def html_den_metn(h: str) -> str:
    h = re.sub(r"(?is)<(script|style).*?</\1>", " ", h or "")
    h = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    return html.unescape(h)


def metn_faylini_oxu(yol: str) -> str:
    """Qaralama mətni yalnız layihə qovluğunun içindəki fayldan götürülür."""
    p = Path(yol)
    if not p.is_absolute():
        p = (Path.cwd() / p)
    p = p.resolve()
    if KOK not in p.parents:
        raise PoctXetasi("Qaralama mətni yalnız layihə qovluğunun içindəki fayldan götürülə bilər.")
    if not p.exists():
        raise PoctXetasi(f"Fayl tapılmadı: {yol}")
    metn = p.read_text(encoding="utf-8-sig").strip()
    if not metn:
        raise PoctXetasi("Qaralama mətni boşdur.")
    return metn


# ---------------------------------------------------------------- test rejimi

def _nisbi_tarix(deyer: str) -> datetime:
    """'bugun 09:15', '-3g 14:20', '+2g 11:00' və ya '2026-12-18 09:15'."""
    deyer = deyer.strip()
    m = re.fullmatch(r"(bugun|[+-]\d+g)\s+(\d{1,2}):(\d{2})", deyer)
    if m:
        gun = 0 if m.group(1) == "bugun" else int(m.group(1)[:-1])
        d = date.today() + timedelta(days=gun)
        return datetime(d.year, d.month, d.day, int(m.group(2)), int(m.group(3)))
    return datetime.strptime(deyer, "%Y-%m-%d %H:%M")


class TestPoct:
    """texniki/test-data/ qovluğundakı nümunə maillərlə işləyir."""

    rejim = "test"

    def _mailler(self) -> list[dict]:
        if not TEST_MAILLER.exists():
            raise PoctXetasi(f"Test mailləri tapılmadı: {TEST_MAILLER}")
        netice = []
        for f in sorted(TEST_MAILLER.glob("*.txt")):
            bash, _, beden = f.read_text(encoding="utf-8-sig").partition("\n\n")
            b = {}
            for setir in bash.splitlines():
                if ":" in setir:
                    a, d = setir.split(":", 1)
                    b[a.strip().lower()] = d.strip()
            netice.append({
                "id": f.stem,
                "kimden": b.get("kimden", ""),
                "kime": b.get("kime", ""),
                "surat": b.get("surat", ""),
                "movzu": b.get("movzu", ""),
                "tarix": _nisbi_tarix(b.get("tarix", "bugun 09:00")),
                "onem": b.get("onem", "normal"),
                "cavablanib": b.get("cavablanib", "xeyr").lower() in ("beli", "bəli", "he", "hə"),
                "elave": b.get("elave", ""),
                "beden": beden.strip(),
            })
        return netice

    # cavabsiz() siyahısı hansı tarixə qədər tamdır: None — bütün axtarış müddəti boyu tamdır
    cavabsiz_tam_qeder = None

    def siyahi(self, baslangic: datetime) -> list[dict]:
        return [m for m in self._mailler() if m["tarix"] >= baslangic]

    def say(self, baslangic: datetime) -> int:
        """Gələnlər qovluğuna baslangic-dən bəri gələn maillərin sayı (həddsiz)."""
        return len(self.siyahi(baslangic))

    def oxu(self, mail_id: str) -> dict:
        for m in self._mailler():
            if m["id"] == mail_id:
                return m
        raise PoctXetasi(f"Mail tapılmadı: {mail_id}")

    def cavabsiz(self, gun: int) -> list[dict]:
        hed = datetime.now() - timedelta(days=gun)
        return [m for m in self._mailler() if not m["cavablanib"] and m["tarix"] <= hed]

    def teqvim(self, bas: date, son: date) -> list[dict]:
        if not TEST_TEQVIM.exists():
            return []
        netice = []
        for t in json.loads(TEST_TEQVIM.read_text(encoding="utf-8")):
            b = _nisbi_tarix(t["baslangic"])
            if bas <= b.date() < son:
                netice.append({
                    "baslangic": b.strftime("%Y-%m-%d %H:%M"),
                    "son": _nisbi_tarix(t["son"]).strftime("%H:%M"),
                    "movzu": t["movzu"],
                    "yer": t.get("yer", ""),
                    "teskilatci": t.get("teskilatci", ""),
                })
        return sorted(netice, key=lambda x: x["baslangic"])

    def qaralama(self, metn: str, cavab_id: str | None, kime: str | None, movzu: str | None) -> dict:
        if cavab_id:
            m = self.oxu(cavab_id)
            kime, movzu = m["kimden"], "RE: " + m["movzu"]
        TEST_QARALAMALAR.mkdir(parents=True, exist_ok=True)
        ad = datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-{cavab_id}" if cavab_id else "-yeni")
        yol = TEST_QARALAMALAR / f"{ad}.json"
        yol.write_text(json.dumps({"kime": kime, "movzu": movzu, "cavab_id": cavab_id, "metn": metn},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        return {"saxlanildi": str(yol.relative_to(KOK)).replace("\\", "/"), "kime": kime, "movzu": movzu}


# ---------------------------------------------------------------- Exchange (EWS) rejimi

class EwsPoct:
    """Lokal Exchange serverinə EWS ilə qoşulur. Yalnız oxumaq və qaralama saxlamaq."""

    rejim = "ews"

    def __init__(self, ayarlar: dict):
        try:
            import exchangelib as ex  # noqa: F401
        except ImportError:
            raise PoctXetasi("exchangelib quraşdırılmayıb: python -m pip install -r texniki/poct/requirements.txt")
        from exchangelib import Account, BASIC, Configuration, Credentials, DELEGATE, EWSTimeZone, NTLM

        self.ayarlar = ayarlar
        lazim = ["EXCHANGE_URL", "EXCHANGE_USER", "EXCHANGE_EMAIL"]
        catismir = [a for a in lazim if not ayarlar.get(a)]
        if catismir:
            raise PoctXetasi("Ayar faylında doldurulmayıb: " + ", ".join(catismir))
        sifre = sifreni_al(ayarlar["EXCHANGE_USER"])

        if ayarlar.get("EXCHANGE_SSL_YOXLA", "beli").lower() in ("xeyr", "no", "false", "0"):
            from exchangelib.protocol import BaseProtocol, NoVerifyHTTPAdapter
            BaseProtocol.HTTP_ADAPTER_CLS = NoVerifyHTTPAdapter

        auth = {"NTLM": NTLM, "BASIC": BASIC}.get(ayarlar.get("EXCHANGE_AUTH", "NTLM").upper(), NTLM)
        config = Configuration(
            service_endpoint=ayarlar["EXCHANGE_URL"],
            credentials=Credentials(ayarlar["EXCHANGE_USER"], sifre),
            auth_type=auth,
        )
        self.hesab = Account(primary_smtp_address=ayarlar["EXCHANGE_EMAIL"], config=config,
                             autodiscover=False, access_type=DELEGATE)
        self.menim_unvanim = ayarlar["EXCHANGE_EMAIL"].lower()
        self.tz = EWSTimeZone.localzone()

    # --- qısa id-lər (uzun EWS id-ləri əvəzinə m1, m2 ... — token qənaəti)
    def _qisa_id(self, uzun: str) -> str:
        v = vezziyyeti_oxu()
        idler = v.setdefault("idler", {})
        for q, u in idler.items():
            if u == uzun:
                return q
        n = v.get("son_id", 0) + 1
        v["son_id"] = n
        idler[f"m{n}"] = uzun
        if len(idler) > 500:                         # köhnələri at
            for q in list(idler)[: len(idler) - 500]:
                del idler[q]
        vezziyyeti_yaz(v)
        return f"m{n}"

    def _uzun_id(self, qisa: str) -> str:
        uzun = vezziyyeti_oxu().get("idler", {}).get(qisa)
        if not uzun:
            raise PoctXetasi(f"Mail tapılmadı: {qisa} (əvvəlcə 'yeni' və ya 'cavabsiz' işlədin)")
        return uzun

    def _ews_vaxt(self, dt: datetime):
        from exchangelib import EWSDateTime
        return EWSDateTime.from_datetime(dt.replace(tzinfo=self.tz))

    def _mail(self, item) -> dict:
        def unvan(mb):
            return f"{mb.name} <{mb.email_address}>" if mb and mb.name else (mb.email_address if mb else "")
        beden = item.text_body or html_den_metn(str(item.body or ""))
        return {
            "id": self._qisa_id(item.id),
            "kimden": unvan(item.sender),
            "kime": ", ".join(unvan(r) for r in (item.to_recipients or [])),
            "surat": ", ".join(unvan(r) for r in (item.cc_recipients or [])),
            "movzu": item.subject or "",
            "tarix": item.datetime_received.astimezone(self.tz).replace(tzinfo=None),
            "onem": {"High": "yuksek", "Low": "asagi"}.get(item.importance, "normal"),
            "elave": "var" if item.has_attachments else "",
            "beden": beden,
            "_sohbet": getattr(item.conversation_id, "id", None),
        }

    _SAHELER = ("id", "changekey", "subject", "sender", "to_recipients", "cc_recipients",
                "datetime_received", "importance", "has_attachments", "conversation_id",
                "text_body", "body")

    def siyahi(self, baslangic: datetime) -> list[dict]:
        q = (self.hesab.inbox.filter(datetime_received__gte=self._ews_vaxt(baslangic))
             .only(*self._SAHELER).order_by("-datetime_received"))
        return [self._mail(i) for i in q[:SIYAHI_HEDDI]]

    def say(self, baslangic: datetime) -> int:
        """Gələnlər qovluğuna baslangic-dən bəri gələn maillərin sayı — serverdə sayılır (yalnız oxumaq, həddsiz)."""
        return self.hesab.inbox.filter(datetime_received__gte=self._ews_vaxt(baslangic)).count()

    def oxu(self, mail_id: str) -> dict:
        item = self.hesab.inbox.get(id=self._uzun_id(mail_id))
        return self._mail(item)

    def cavabsiz(self, gun: int) -> list[dict]:
        indi = datetime.now()
        bas, hed = indi - timedelta(days=CAVABSIZ_GERI_GUN), indi - timedelta(days=gun)
        # Göndərilmişlər qovluğunda cavab olan söhbətlər
        cavablanmis = {
            getattr(i.conversation_id, "id", None)
            for i in self.hesab.sent.filter(datetime_sent__gte=self._ews_vaxt(bas)).only("conversation_id")
        }
        q = (self.hesab.inbox.filter(datetime_received__gte=self._ews_vaxt(bas),
                                     datetime_received__lte=self._ews_vaxt(hed))
             .only(*self._SAHELER).order_by("-datetime_received"))
        netice, baxildi, son_baxilan = [], 0, None
        self.cavabsiz_tam_qeder = None
        for i in q[:CAVABSIZ_BAXIS_HEDDI]:
            baxildi += 1
            son_baxilan = i.datetime_received.astimezone(self.tz).replace(tzinfo=None)
            if getattr(i.conversation_id, "id", None) in cavablanmis:
                continue
            if i.sender and (i.sender.email_address or "").lower() == self.menim_unvanim:
                continue
            # Yalnız birbaşa mənə ("Kimə" sahəsində) yazılanlar: surət (CC) və ümumi göndərişlər cavab gözləmir
            kime = {(r.email_address or "").lower() for r in (i.to_recipients or [])}
            if self.menim_unvanim not in kime:
                continue
            netice.append(self._mail(i))
            if len(netice) >= SIYAHI_HEDDI:
                self.cavabsiz_tam_qeder = son_baxilan      # yalnız bu tarixdən yenilər tam yoxlanıb
                break
        else:
            if baxildi >= CAVABSIZ_BAXIS_HEDDI:
                self.cavabsiz_tam_qeder = son_baxilan
        return netice

    def teqvim(self, bas: date, son: date) -> list[dict]:
        b = self._ews_vaxt(datetime(bas.year, bas.month, bas.day))
        s = self._ews_vaxt(datetime(son.year, son.month, son.day))
        netice = []
        for t in self.hesab.calendar.view(start=b, end=s).only(
                "subject", "start", "end", "location", "organizer", "is_all_day"):
            netice.append({
                "baslangic": t.start.astimezone(self.tz).strftime("%Y-%m-%d %H:%M"),
                "son": t.end.astimezone(self.tz).strftime("%H:%M"),
                "movzu": t.subject or "",
                "yer": t.location or "",
                "teskilatci": getattr(t.organizer, "name", "") or "",
            })
        return netice

    def qaralama(self, metn: str, cavab_id: str | None, kime: str | None, movzu: str | None) -> dict:
        from exchangelib import Mailbox, Message
        if cavab_id:
            item = self.hesab.inbox.get(id=self._uzun_id(cavab_id))
            movzu = "RE: " + (item.subject or "")
            cavab = item.create_reply(subject=movzu, body=metn)
            cavab.save(self.hesab.drafts)          # yalnız Qaralamalar qovluğunda saxlanır
            kime = item.sender.email_address if item.sender else ""
        else:
            m = Message(account=self.hesab, folder=self.hesab.drafts, subject=movzu, body=metn,
                        to_recipients=[Mailbox(email_address=kime)])
            m.save()                                # yalnız Qaralamalar qovluğunda saxlanır
        return {"saxlanildi": "Exchange: Qaralamalar", "kime": kime, "movzu": movzu}


# ---------------------------------------------------------------- komandalar

def poct_ac():
    ayarlar = ayarlari_oxu()
    rejim = ayarlar.get("POCT_REJIMI", "test").lower()
    if rejim == "ews":
        return EwsPoct(ayarlar)
    if rejim == "test":
        return TestPoct()
    raise PoctXetasi(f"POCT_REJIMI yalnız 'test' və ya 'ews' ola bilər, indi: {rejim}")


def qisa(m: dict, yalniz_basliq: bool = False) -> dict:
    """Siyahı üçün yığcam görünüş. yalniz_basliq=True: mailin mətni göstərilmir."""
    d = {
        "id": m["id"],
        "kimden": m["kimden"],
        "movzu": m["movzu"],
        "tarix": m["tarix"].strftime("%Y-%m-%d %H:%M"),
    }
    if not yalniz_basliq:
        d["ilk_setirler"] = qisalt(m["beden"], ILK_SETIR_UZUNLUGU)
    if m.get("surat"):
        d["surat"] = m["surat"]
    if m.get("onem") and m["onem"] != "normal":
        d["onem"] = m["onem"]
    if m.get("elave"):
        d["elave"] = m["elave"]
    return d


def k_yeni(p, a) -> dict:
    v = vezziyyeti_oxu()
    indi = datetime.now()
    if a.hamisi or not v.get("son_yoxlama"):
        bas = indi - timedelta(days=a.gun)
    else:
        bas = datetime.fromisoformat(v["son_yoxlama"])
    mailler = sorted(p.siyahi(bas), key=lambda m: m["tarix"], reverse=True)
    if not a.hamisi:
        v = vezziyyeti_oxu()
        v["son_yoxlama"] = indi.isoformat(timespec="seconds")
        vezziyyeti_yaz(v)
    gosterilen = mailler[: a.limit] if a.limit else mailler
    return {"rejim": p.rejim, "baslangic": bas.strftime("%Y-%m-%d %H:%M"), "say": len(mailler),
            "mailler": [qisa(m, a.yalniz_basliq) for m in gosterilen]}


def k_oxu(p, a) -> dict:
    m = p.oxu(a.id)
    d = qisa(m)
    del d["ilk_setirler"]
    d["kime"] = m["kime"]
    d["metn"] = m["beden"][:TAM_MAIL_HEDDI]
    if len(m["beden"]) > TAM_MAIL_HEDDI:
        d["qisaldilib"] = True
    return {"rejim": p.rejim, "mail": d}


def k_cavabsiz(p, a) -> dict:
    mailler = sorted(p.cavabsiz(a.gun), key=lambda m: m["tarix"])
    netice = []
    for m in mailler[: a.limit] if a.limit else mailler:
        d = qisa(m, a.yalniz_basliq)
        d["gun_kecib"] = (datetime.now() - m["tarix"]).days
        netice.append(d)
    return {"rejim": p.rejim, "en_azi_gun": a.gun, "say": len(mailler), "mailler": netice}


def k_teqvim(p, a) -> dict:
    bas = date.fromisoformat(a.tarix) if a.tarix else date.today()
    son = bas + timedelta(days=a.gun_sayi)
    return {"rejim": p.rejim, "bas": bas.isoformat(), "gun_sayi": a.gun_sayi, "gorusler": p.teqvim(bas, son)}


def k_qaralama(p, a) -> dict:
    if not a.cavab and not (a.kime and a.movzu):
        raise PoctXetasi("Ya --cavab <id>, ya da --kime və --movzu verilməlidir.")
    metn = metn_faylini_oxu(a.fayl)
    kime = a.kime
    if kime == "ozum":                       # sınaq üçün: poçt qutusunun öz ünvanı
        kime = ayarlari_oxu().get("EXCHANGE_EMAIL")
        if not kime:
            raise PoctXetasi("--kime ozum üçün EXCHANGE_EMAIL ayarı lazımdır.")
    netice = p.qaralama(metn, a.cavab, kime, a.movzu)
    netice["qeyd"] = "Qaralama saxlanıldı. GÖNDƏRİLMƏYİB — sahibi özü yoxlayıb göndərir."
    return {"rejim": p.rejim, **netice}


def parser_qur() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="poct.py", description="Exchange: yalnız oxumaq və qaralama.")
    alt = ap.add_subparsers(dest="komanda", required=True)

    s = alt.add_parser("yeni", help="yeni mailləri siyahıla")
    s.add_argument("--hamisi", action="store_true", help="son yoxlamaya baxmadan son --gun günün hamısı")
    s.add_argument("--gun", type=int, default=3, help="neçə gün geri (ilk dəfə və ya --hamisi ilə)")
    s.add_argument("--limit", type=int, help="ən çox neçə mail göstərilsin")
    s.add_argument("--yalniz-basliq", action="store_true", help="mailin mətnini göstərmə")
    s.set_defaults(f=k_yeni)

    s = alt.add_parser("oxu", help="bir maili tam oxu")
    s.add_argument("id")
    s.set_defaults(f=k_oxu)

    s = alt.add_parser("cavabsiz", help="cavabsız qalan mailləri tap")
    s.add_argument("--gun", type=int, default=2, help="ən azı neçə gündür cavabsızdır")
    s.add_argument("--limit", type=int, help="ən çox neçə mail göstərilsin")
    s.add_argument("--yalniz-basliq", action="store_true", help="mailin mətnini göstərmə")
    s.set_defaults(f=k_cavabsiz)

    s = alt.add_parser("teqvim", help="təqvimi oxu")
    s.add_argument("--tarix", help="YYYY-MM-DD (standart: bu gün)")
    s.add_argument("--gun-sayi", type=int, default=1)
    s.set_defaults(f=k_teqvim)

    s = alt.add_parser("qaralama", help="qaralama yarat (göndərilmir)")
    s.add_argument("--cavab", help="cavab verilən mailin id-si")
    s.add_argument("--kime", help="yeni mail üçün ünvan ('ozum' — poçt qutusunun öz ünvanı)")
    s.add_argument("--movzu", help="yeni mail üçün mövzu")
    s.add_argument("--fayl", required=True, help="qaralama mətni olan fayl (layihə qovluğu içində)")
    s.set_defaults(f=k_qaralama)
    return ap


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = parser_qur().parse_args(argv)
    try:
        netice = a.f(poct_ac(), a)
        print(json.dumps(netice, ensure_ascii=False, indent=1))
        return 0
    except PoctXetasi as e:
        print(json.dumps({"xeta": str(e)}, ensure_ascii=False))
        return 1
    except Exception as e:  # qoşulma xətaları və s. — şifrəni göstərmədən
        print(json.dumps({"xeta": f"{type(e).__name__}: {qisalt(str(e), 300)}"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
