"""
Redmine proqramının böyük həcm sınağı — uydurma məlumatla, şəbəkəsiz. İşə salma:  python texniki/redmine/test_redmine_hecm.py

Saxta Redmine (yalnız GET cavabları, yaddaşda): minlərlə tapşırıq, çoxlu struktur (alt strukturlar,
bağlı layihələr) və icraçı. ApiRedmine-ın ÖZ kodu işləyir, yalnız _oxu (şəbəkə) saxta serverlə əvəz olunur.

Yoxlanır:
1) Bütün səhifələr oxunur (server limiti 100-dən kiçik olsa belə — Redmine bunu edə bilər), heç nə təkrarlanmır.
2) heftelik: şöbələr üzrə saylar, şöbəsiz say, tanınmayanlar — müstəqil hesablanmış gözləntiyə bərabərdir.
   Bölgü: əvvəl struktur (və üst strukturu), sonra icraçı.
3) Köhnə gecikənlər (30 gündən çox): hər şöbədə say və ən köhnəsi; 30 gün — köhnə deyil, 31 — köhnədir.
4) strukturlar: hər layihənin sayı düzdür, cəmi = bütün tapşırıqlar; az sorğulu yol seçilir.
5) Qoruyucu hədd (EN_COX) çatanda "kesildi": true.
6) Yığcamlıq: heftelik və brif çıxışı tapşırıq sayından asılı olmayaraq kiçik qalır.
7) Vaxt: sorğu sayı və real gecikmə ilə təxmini vaxt.
"""

from __future__ import annotations

import io
import json
import random
import sys
import tempfile
import time
from contextlib import redirect_stdout
from datetime import date, timedelta
from pathlib import Path

RD_QOV = Path(__file__).resolve().parent
TEXNIKI = RD_QOV.parent
sys.path[:0] = [str(RD_QOV), str(TEXNIKI)]
import redmine as rd  # noqa: E402
import brif_melumat  # noqa: E402

XETALAR: list[str] = []
SORGU_GECIKMESI = 0.3     # tipik daxili Redmine: 0.1–0.3 san/sorğu (100-lük səhifə ən yavaşı)


def yoxla(serh: str, sert: bool):
    print(("  ok   " if sert else "  SƏHV ") + serh)
    if not sert:
        XETALAR.append(serh)


# ---------------------------------------------------------------- uydurma məlumat

BU_GUN = date.today()
BAS, SON = rd.hesabat_heftesi(BU_GUN)
STATUS_ADI = {1: "New", 2: "In Progress", 4: "Feedback", 3: "Resolved", 5: "Closed", 6: "Rejected"}
REDMINE_ACIQ = {1, 2, 4, 3}              # Redmine-də "open" (is_closed = false)


def melumat_qur(tapsiriq_sayi: int, toxum: int = 7):
    rnd = random.Random(toxum)
    layiheler, pid = [], 0

    def layihe(ad, ust=None, status=1):
        nonlocal pid
        pid += 1
        p = {"id": pid, "name": ad, "status": status}
        if ust:
            p["parent"] = {"id": ust["id"], "name": ust["name"]}
        layiheler.append(p)
        return p

    data = layihe("Data şöbəsi")
    data_alt = [layihe(f"Data layihə {i}", data) for i in range(15)]
    sebeke = layihe("Şəbəkə şöbəsi")
    sebeke_alt = [layihe(f"Şəbəkə işi {i}", sebeke, status=5 if i % 4 == 0 else 1) for i in range(10)]
    pts = layihe("Proqram şöbəsi")
    pts_alt = [layihe(f"İşçi {i} strukturu", pts) for i in range(40)]
    diger = [layihe(f"Ümumi layihə {i}", status=5 if i % 5 == 0 else 1) for i in range(80)]
    layihe("Arxiv layihəsi", status=9)

    # icraçılar: 300 nəfər; reyestrdə 60-ı (20 Data, 15 Şəbəkə, 25 PTŞ); qalanı departamentdən kənar
    adlar_ = ["Rauf", "Kamal", "Elvin", "Orxan", "Leyla", "Aynur", "Sənan", "Nigar", "Fərid", "Səbinə"]
    soyadlar = ["Sınaqov", "Misallı", "Örnəkov", "Uydurov", "Qəlibli", "Təcrübəli", "Nümunəli", "Yoxlamov"]
    # hər icraçının soyadı unikaldır və yalnız hərflərdən ibarətdir (adlar.py rəqəmləri nəzərə almır)
    heca = ["ba", "de", "fi", "go", "lu", "ma", "ne", "ri", "so", "tu"]
    icracilar = []
    for i in range(300):
        soyad = soyadlar[i % 8] + heca[i % 10] + heca[(i // 10) % 10] + heca[(i // 100) % 10] + "li"
        icracilar.append({"id": 1000 + i, "name": f"{adlar_[i % 10]} {soyad}"})
    sobe_of = {}
    for i, x in enumerate(icracilar[:60]):
        sobe_of[x["id"]] = "Data" if i < 20 else "Şəbəkə" if i < 35 else "PTŞ"
    reyestr = ["## Şöbələr", "",
               "| Şöbə | Qısa ad | Müdir | Hesabat necə gəlir | Hesabat vaxtı | Redmine strukturu |",
               "| --- | --- | --- | --- | --- | --- |",
               "| Data şöbəsi | Data | — | mail | — | Data şöbəsi |",
               "| Şəbəkə şöbəsi | Şəbəkə | — | mail | — | Şəbəkə şöbəsi |",
               "| Proqram şöbəsi | PTŞ | — | portal | — | Proqram şöbəsi |", "",
               "## Şəxslər", "",
               "| Ad (düzgün yazılış) | Rol | Şöbə | Mail | Portalda görünüşü | Redmine-da görünüşü | Redmine id | Ad variantları |",
               "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    # reyestrdə yarısının Redmine id-si var, yarısı yalnız adla tanınır — ad uyğunlaşdırması da sınanır
    for i, x in enumerate(icracilar[:60]):
        tid = str(x["id"]) if i % 2 == 0 else ""
        reyestr.append(f"| {x['name']} | İşçi | {sobe_of[x['id']]} | | | | {tid} | |")

    gorunen = [p for p in layiheler if p["status"] != 9]        # arxiv layihəsinin tapşırıqları görünmür
    agirliq = [8 if p in data_alt + sebeke_alt + pts_alt else 3 for p in gorunen]
    tapsiriqlar = []
    for i in range(tapsiriq_sayi):
        p = rnd.choices(gorunen, agirliq)[0]
        st = rnd.choices([1, 2, 4, 3, 5, 6], [25, 15, 5, 5, 45, 5])[0]
        r = rnd.random()
        if r < 0.15:
            yen = rnd.choice([BAS, SON, (date.fromisoformat(BAS) + timedelta(days=2)).isoformat()])
        else:
            yen = (BU_GUN - timedelta(days=rnd.randint(0, 500))).isoformat()
        t = {"id": 50000 + i, "project": {"id": p["id"], "name": p["name"]},
             "status": {"id": st, "name": STATUS_ADI[st]},
             "author": {"id": 1, "name": "Rəhbər Uydurma"},
             "subject": f"Uydurma tapşırıq {i}", "done_ratio": rnd.choice([0, 30, 60]),
             "updated_on": yen + "T10:00:00Z"}
        q = rnd.random()
        if q < 0.85:
            t["assigned_to"] = rnd.choice(icracilar[:60] if rnd.random() < 0.5 else icracilar)
        q = rnd.random()
        if q < 0.25:
            t["due_date"] = (BU_GUN + timedelta(days=rnd.randint(-400, -31))).isoformat()
        elif q < 0.30:
            t["due_date"] = (BU_GUN - timedelta(days=rnd.choice([30, 31]))).isoformat()   # sərhəd
        elif q < 0.55:
            t["due_date"] = (BU_GUN + timedelta(days=rnd.randint(-29, 60))).isoformat()
        tapsiriqlar.append(t)
    return layiheler, tapsiriqlar, "\n".join(reyestr) + "\n", sobe_of


class SaxtaRedmine:
    """Redmine REST-in lazım olan hissəsi: /users/current, /projects, /issues (yalnız GET; süzgəclər, səhifələr)."""

    def __init__(self, layiheler, tapsiriqlar, limit_heddi=100):
        self.layiheler, self.tapsiriqlar, self.limit_heddi = layiheler, tapsiriqlar, limit_heddi
        self.sorgu = 0
        self.gorunen_layihe = {p["id"] for p in layiheler if p["status"] != 9}

    def _sehife(self, elementler, p, acar):
        limit = min(int(p.get("limit", 25)), self.limit_heddi)           # Redmine limiti özü kiçildir
        offset = int(p.get("offset", 0))
        return {acar: elementler[offset:offset + limit], "total_count": len(elementler),
                "offset": offset, "limit": limit}

    def oxu(self, yol, p=None):
        self.sorgu += 1
        p = p or {}
        if yol == "/users/current.json":
            return {"user": {"id": 1}}
        if yol == "/projects.json":
            st = {int(x) for x in str(p.get("status", "1")).split("|")}
            return self._sehife([x for x in self.layiheler if x["status"] in st], p, "projects")
        if yol == "/issues.json":
            s = [t for t in self.tapsiriqlar if t["project"]["id"] in self.gorunen_layihe]
            st = str(p.get("status_id", "open"))
            if st == "open":
                s = [t for t in s if t["status"]["id"] in REDMINE_ACIQ]
            elif st != "*":
                ids = {int(x) for x in st.split("|")}
                s = [t for t in s if t["status"]["id"] in ids]
            if "updated_on" in p:
                a, b = p["updated_on"][2:].split("|")
                s = [t for t in s if a <= t["updated_on"][:10] <= b]
            if "project_id" in p:
                s = [t for t in s if t["project"]["id"] == int(p["project_id"])]   # subproject_id=!*
            if p.get("assigned_to_id") == "me":
                s = [t for t in s if t.get("assigned_to", {}).get("id") == 1]
            if p.get("author_id") == "me":
                s = [t for t in s if t["author"]["id"] == 1]
            s = sorted(s, key=lambda t: t["id"])
            return self._sehife(s, p, "issues")
        raise AssertionError(f"gözlənilməz sorğu: {yol}")


def api_qur(server):
    t = rd.ApiRedmine.__new__(rd.ApiRedmine)
    t.unvan, t._acar, t._ssl, t.kesildi = "https://rd.test", "saxta", None, False
    t._oxu = server.oxu
    t.men_id = server.oxu("/users/current.json")["user"]["id"]
    return t


class Arq:
    def __init__(self, **k):
        self.__dict__.update({"bas": BAS, "son": SON, "reyestr": None, "yalniz_say": False, **k})


def gozlenti(layiheler, tapsiriqlar, sobe_of):
    """heftelik-in nəticəsini müstəqil hesablayır (redmine.py-nin kodundan istifadə etmədən; yalnız status ayarları)."""
    ad = {p["id"]: p for p in layiheler}
    kok_sobe = {"Data şöbəsi": "Data", "Şəbəkə şöbəsi": "Şəbəkə", "Proqram şöbəsi": "PTŞ"}
    say, sobesiz, kohne = {}, 0, {}
    for t in tapsiriqlar:
        p = ad[t["project"]["id"]]
        if p["status"] == 9:
            continue
        st = t["status"]["id"]
        gorulen = st in rd.GORULEN_STATUSLAR and BAS <= t["updated_on"][:10] <= SON
        aktiv = st in rd.AKTIV_STATUSLAR
        if not (gorulen or aktiv):
            continue
        sobe = kok_sobe.get(p["name"]) or kok_sobe.get(p.get("parent", {}).get("name", ""))
        if not sobe:
            sobe = sobe_of.get(t.get("assigned_to", {}).get("id"))
        if not sobe:
            sobesiz += 1
            continue
        x = say.setdefault(sobe, {"gorulen": 0, "davam_eden": 0, "kohne_geciken": 0})
        gun = (BU_GUN - date.fromisoformat(t["due_date"])).days if t.get("due_date") else None
        if gorulen:
            x["gorulen"] += 1
        elif gun is not None and gun > 30:
            x["kohne_geciken"] += 1
            kohne.setdefault(sobe, []).append(gun)
        else:
            x["davam_eden"] += 1
    return say, sobesiz, {k: max(v) for k, v in kohne.items()}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    N = 8000
    layiheler, tapsiriqlar, reyestr_md, sobe_of = melumat_qur(N)
    gorunen_say = sum(1 for t in tapsiriqlar if t["project"]["id"] in {p["id"] for p in layiheler if p["status"] != 9})
    print(f"Uydurma Redmine: {N} tapşırıq, {len(layiheler)} struktur (bağlı və arxiv daxil), 300 icraçı, hesabat həftəsi {BAS}..{SON}")

    with tempfile.TemporaryDirectory() as q:
        rf = Path(q) / "insanlar.md"
        rf.write_text(reyestr_md, encoding="utf-8")
        gozle_say, gozle_sobesiz, gozle_en_kohne = gozlenti(layiheler, tapsiriqlar, sobe_of)

        print("1) Bütün səhifələr (server limiti 25 — 100 istəsək də)")
        s25 = SaxtaRedmine(layiheler, tapsiriqlar, limit_heddi=25)
        hamisi = api_qur(s25)._hamisi({"status_id": "*"})
        yoxla(f"bütün görünən tapşırıqlar oxundu: {len(hamisi)} = {gorunen_say}", len(hamisi) == gorunen_say)
        yoxla("təkrar yoxdur", len({t["id"] for t in hamisi}) == len(hamisi))

        print("2-3) heftelik: saylar, bölgü (struktur -> icraçı), köhnə gecikənlər")
        for limit in (100, 25):
            srv = SaxtaRedmine(layiheler, tapsiriqlar, limit_heddi=limit)
            api = api_qur(srv)
            b = time.perf_counter()
            n = rd.k_heftelik(api, Arq(reyestr=str(rf)))
            cpu = time.perf_counter() - b
            yoxla(f"[limit {limit}] şöbələr üzrə saylar gözləntiyə bərabərdir",
                  n["sobe_uzre_say"] == gozle_say)
            yoxla(f"[limit {limit}] şöbəsiz say: {n['sobesiz_say']} = {gozle_sobesiz}", n["sobesiz_say"] == gozle_sobesiz)
            yoxla(f"[limit {limit}] kesildi = false", n["kesildi"] is False)
            if limit == 100:
                print(f"     sorğu: {srv.sorgu}, proqramın öz vaxtı: {cpu:.1f} san, "
                      f"təxmini ümumi vaxt: {cpu + srv.sorgu * SORGU_GECIKMESI:.0f} san")
                heftelik_n, heftelik_sorgu, heftelik_vaxt = n, srv.sorgu, cpu + srv.sorgu * SORGU_GECIKMESI
        n = heftelik_n
        for sobe, v in n["sobeler"].items():
            k = v["kohne_gecikenler"]
            yoxla(f"{sobe}: köhnə gecikən {k['say']}, ən köhnəsi {k['en_kohne_gun']} gün (#{(k['en_kohne'] or {}).get('id')})",
                  k["say"] == gozle_say[sobe]["kohne_geciken"] and k["en_kohne_gun"] == gozle_en_kohne.get(sobe, 0))
            yoxla(f"{sobe}: siyahılar ≤ {rd.HEFTELIK_SIYAHI}, qalanı sayla",
                  len(v["davam_eden"]) <= rd.HEFTELIK_SIYAHI and len(v["gorulen"]) <= rd.HEFTELIK_SIYAHI
                  and v["siyahidan_kenar"]["davam_eden"] == max(0, v["davam_eden_say"] - rd.HEFTELIK_SIYAHI))
            yoxla(f"{sobe}: davam edənlərin heç biri 30 gündən çox gecikmiş deyil",
                  all(x.get("gun_qalib", 0) >= -30 for x in v["davam_eden"]))
        usullar = {x["sobe_usulu"] for v in n["sobeler"].values() for x in v["davam_eden"] + v["gorulen"]}
        yoxla(f"hər iki bölgü üsulu işləyir: {sorted(usullar)}", usullar == {"struktur", "icraci"})

        print("   sərhəd: 30 gün gecikən — davam edən, 31 gün — köhnə")
        kicik = [dict(tapsiriqlar[0], id=1, status={"id": 1, "name": "New"},
                      project={"id": 1, "name": "Data şöbəsi"}, due_date=(BU_GUN - timedelta(days=g)).isoformat())
                 for g in (30, 31)]
        kicik[1]["id"] = 2
        sn = rd.k_heftelik(api_qur(SaxtaRedmine(layiheler, kicik)), Arq(reyestr=str(rf)))["sobeler"]["Data"]
        yoxla("30 gün -> davam edən, 31 gün -> köhnə (say 1, ən köhnəsi 31, #2)",
              [x["id"] for x in sn["davam_eden"]] == [1] and sn["kohne_gecikenler"] == {
                  "say": 1, "en_kohne_gun": 31, "en_kohne": {"id": 2, "son_tarix": kicik[1]["due_date"]}})

        print("4) strukturlar")
        for limit in (100, 25):
            srv = SaxtaRedmine(layiheler, tapsiriqlar, limit_heddi=limit)
            b = time.perf_counter()
            st = rd.k_strukturlar(api_qur(srv), Arq(reyestr=str(rf)))
            cpu = time.perf_counter() - b
            gozle = {}
            for t in tapsiriqlar:
                gozle[t["project"]["name"]] = gozle.get(t["project"]["name"], 0) + 1
            ok = all(x["cemi"] == (gozle.get(x["struktur"], 0) if x["layihe"] != "arxiv" else 0) for x in st["strukturlar"])
            yoxla(f"[limit {limit}] {st['struktur_sayi']} struktur, hər birinin sayı düz, cəmi {st['tapsiriq_cemi']} = {gorunen_say}",
                  ok and st["tapsiriq_cemi"] == gorunen_say and st["struktur_sayi"] == len(layiheler))
            print(f"     sorğu: {srv.sorgu} (layihəyə görə olsaydı: {2 * len(layiheler) + 2}), "
                  f"təxmini vaxt: {cpu + srv.sorgu * SORGU_GECIKMESI:.0f} san")
        bag = {x["struktur"]: x["sobe"] for x in st["strukturlar"]}
        yoxla("alt struktur üst struktura görə şöbəyə bağlanır", bag.get("Data layihə 3") == "Data"
              and bag.get("İşçi 7 strukturu") == "PTŞ" and bag.get("Ümumi layihə 2") == "")

        print("5) Qoruyucu hədd")
        kohne_hedd = rd.EN_COX
        rd.EN_COX = 1000
        try:
            api = api_qur(SaxtaRedmine(layiheler, tapsiriqlar))
            yoxla("hədd çatanda kesildi = true", rd.k_heftelik(api, Arq(reyestr=str(rf)))["kesildi"] is True)
        finally:
            rd.EN_COX = kohne_hedd

        print("6) Yığcamlıq")
        olcu = len(json.dumps(heftelik_n, ensure_ascii=False))
        yoxla(f"heftelik çıxışı: {olcu // 1024} KB (< 40 KB) — {N} tapşırıqda", olcu < 40 * 1024)
        olcu_say = len(json.dumps(rd.k_heftelik(api_qur(SaxtaRedmine(layiheler, tapsiriqlar)),
                                                Arq(reyestr=str(rf), yalniz_say=True)), ensure_ascii=False))
        yoxla(f"heftelik --yalniz-say: {olcu_say} bayt (< 2 KB)", olcu_say < 2048)
        yoxla(f"tanınmadı: ən çox {rd.TANINMADI_SIYAHI} ad, qalanı sayla "
              f"({len(heftelik_n['taninmadi'])} + {heftelik_n.get('taninmadi_daha')})",
              len(heftelik_n["taninmadi"]) <= rd.TANINMADI_SIYAHI and "taninmadi_daha" in heftelik_n)

        # brif: rəhbərin özünə təyin olunan və verdiyi minlərlə tapşırıq
        for t in tapsiriqlar[::3]:
            t["assigned_to"] = {"id": 1, "name": "Rəhbər Uydurma"}
        srv = SaxtaRedmine(layiheler, tapsiriqlar)
        kohne_ac = rd.redmine_ac
        rd.redmine_ac = lambda _r: api_qur(srv)
        try:
            b = time.perf_counter()
            tam = brif_melumat.tapsiriq_melumati()
            cpu = time.perf_counter() - b
        finally:
            rd.redmine_ac = kohne_ac
        cixis = brif_melumat.yigcam_cixis({"tapsiriq": tam})["tapsiriq"]
        tam_olcu, cixis_olcu = len(json.dumps(tam, ensure_ascii=False)), len(json.dumps(cixis, ensure_ascii=False))
        yoxla(f"brif tapşırıqları: aktiv {tam['aktiv_say']}, köhnə gecikən {tam['kohne_gecikenler']['say']}; "
              f"köməkçiyə çıxan {cixis_olcu // 1024} KB (< 20 KB), tam fayl {tam_olcu // 1024} KB",
              cixis_olcu < 20 * 1024)
        yoxla("brif çıxışında köhnə gecikənlər yalnız sayla, siyahılar ≤ 10",
              set(cixis["kohne_gecikenler"]) == {"say", "en_kohne_gun"}
              and all(len(cixis[k]) <= 10 for k in ("gecikenler_son_30_gun", "yaxinlasanlar_3_gun", "yoxlamani_gozleyen")))
        yoxla("brif sayları tam siyahı ilə uyğundur",
              cixis["diger_aktiv_say"] == len(tam["diger_aktiv"])
              and cixis["kohne_gecikenler"]["say"] == len(tam["kohne_gecikenler"]["siyahi"]))

        print("7) Vaxt")
        print(f"     heftelik: {heftelik_sorgu} sorğu, ~{heftelik_vaxt:.0f} san; "
              f"brif tapşırıqları: {srv.sorgu} sorğu, ~{cpu + srv.sorgu * SORGU_GECIKMESI:.0f} san "
              f"(sorğu başına {SORGU_GECIKMESI} san götürülüb)")
        yoxla("heftelik 2 dəqiqədən az çəkir", heftelik_vaxt < 120)

    print()
    if XETALAR:
        print(f"NƏTİCƏ: {len(XETALAR)} SƏHV")
        return 1
    print("NƏTİCƏ: hamısı qaydasındadır")
    return 0


if __name__ == "__main__":
    sys.exit(main())
