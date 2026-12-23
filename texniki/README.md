# Texniki hissə

> ⚠️ **Bu qovluq proqramçı üçündür.** Köməkçilərin qaydalarını dəyişmək üçün bura toxunmaq lazım deyil — `agentler/` və `bilik/` qovluqlarından istifadə edin (bax: `OXU-MENI.md`).

## Nə var

| Yer | Nə |
| --- | --- |
| `.env.example` | Ayarların siyahısı (boş dəyərlərlə, şifrəsiz). Surəti `.env` adı ilə — yalnız bu kompüterdə |
| `sifreni-yaz.bat` / `sifreni_yaz.py` | Exchange şifrəsini Windows Credential Manager-ə yazır (ekranda görünmür) |
| `acari-yaz.bat` / `acari_yaz.py` | Redmine API açarını Windows Credential Manager-ə yazır (ekranda görünmür) |
| `qurasdir-paketler.bat` | Python paketlərini quraşdırır (`paketler/`-də `.whl` varsa internetsiz) |
| `paketler/SIYAHI.md` | Rəsmi yükləmə ünvanları və hash yoxlama qaydası (binar fayl git-də yoxdur) |
| `poct/poct.py` | Exchange (EWS) adapteri: yalnız oxumaq + qaralama. Test və EWS rejimi |
| `poct/test_poct.py` | Təhlükəsizlik (göndərmə/silmə kodu yoxdur) + işləmə testi |
| `redmine/redmine.py` | Redmine REST adapteri: yalnız GET. Test və API rejimi |
| `redmine/test_redmine.py` | Təhlükəsizlik (yalnız GET) + işləmə testi |
| `redmine/test_redmine_hecm.py` | Böyük həcm sınağı: saxta Redmine, 8000 uydurma tapşırıq — bütün səhifələr, saylar, vaxt, yığcamlıq |
| `portal/oxu.js` | API-si olmayan daxili portal üçün brauzerdə işlədilən oxuma skripti |
| `portal/portal.py` | Portalın test rejimi (test səhifəsindən eyni nəticə, şəbəkəsiz) |
| `portal/test_portal.py` | Təhlükəsizlik (klik, forma, şəbəkə yoxdur) + işləmə testi; Node.js varsa `oxu.js`-i də sınayır |
| `brif_melumat.py` | Səhər brifi üçün poçt, təqvim, tapşırıqlar — bir yığcam JSON (yalnız oxuyur) |
| `ofis_ekrani.py` | Bütün sayları bir dəfə hesablayır; `--brif`: brif mətni, tam siyahılar, bildiriş mətni; həmişə ofis ekranının `data.json`-u |
| `adlar.py` | Ad uyğunlaşdırma: sıra, transliterasiya və ata adı fərq etmir; reyestr mənbənin rejiminə görə — test rejimində `test-data/insanlar-test.md`, real rejimdə `bilik/insanlar.md` (qarışmır); tanınmayan/iki nəfərə uyğun ad — "tanınmadı" |
| `test_adlar.py` | Ad testləri (uydurma reyestr); `bilik/adlar-testleri.md` varsa — real hallar da |
| `test_ofis.py` | Say uyğunluğu testi: başlıq = siyahı, brif = bildiriş = səhifə = kartlar; uyğunsuzluqda heç nə yazılmır |
| `ofis/index.html` | Ofis ekranı səhifəsi (claude.ai artifact); məlumatı `data.json`-dan oxuyur |
| `cedvel/` | Cədvəlli tapşırıqların mətnləri (`/qurulum` bunlarla yaradır) |
| `test-data/` | Uydurma "Nümunə Qurum": 15 mail, təqvim, Redmine tapşırıqları, portal səhifəsi, nümunə müqavilə |

## Qaydalar

1. **Şifrə və açar heç bir faylda deyil.** Windows Credential Manager-dədir (`AiKomekciler-Exchange`, `AiKomekciler-Redmine`). Yalnız `.bat` faylları ilə, sahibi özü yazır — Claude görmür və soruşmur.
2. **`.env`-də yalnız şifrəsiz ayarlar.** Claude-un onu oxuması və dəyişməsi qadağandır: `.claude/settings.json`-da `deny` + `.claude/hooks/env-qoruma.ps1` (Bash/PowerShell komandaları üçün). Qorumanın testi: `powershell -NoProfile -File .claude/hooks/test-env-qoruma.ps1`.
3. **Qadağan funksiya kodda yoxdur.** Poçt adapterində göndərmə/silmə/köçürmə, Redmine adapterində GET-dən başqa sorğu, portal skriptində klik/forma/şəbəkə **yazılmayıb**. Testlər bunu hər dəfə yoxlayır. Belə funksiya əlavə etməyin.
4. **Qurumun məlumatı kodda yoxdur.** Ünvanlar `.env`-də (Exchange, Redmine) və `bilik/portallar.md`-də (portallar); adlar, şöbələr — `bilik/`-də. Yeni kod yazanda da belə saxlayın.
5. **Proqramlar yığcam JSON qaytarır** — ağır iş proqramdadır, Claude az oxuyur. Xəta olanda `{"xeta": "..."}`, şifrə/açar göstərilmir.
6. **Saylar bir yerdə.** Brif, bildiriş, ofis ekranı və kartlardakı saylar yalnız `ofis_ekrani.py`-də hesablanır; `yoxla()` uyğunsuzluq tapsa, heç nə yazılmır (`"ok": false`, çıxış kodu 2).

## Komandalar

```text
python texniki/poct/poct.py yeni | yeni --hamisi [--gun 3] | oxu <id> | cavabsiz [--gun 2] | teqvim
python texniki/poct/poct.py qaralama --cavab <id> --fayl <metn-fayli>
python texniki/redmine/redmine.py aciq [--kim men|verdiyim|ikisi] | gecikenler | yaxinlasanlar [--gun 3] | tapsiriq <id>
python texniki/redmine/redmine.py heftelik [--bas YYYY-MM-DD --son YYYY-MM-DD]   # həftəlik hesabat: şöbələr üzrə
python texniki/redmine/redmine.py strukturlar                                    # strukturlar və saylar (məzmunsuz)
python texniki/portal/portal.py test [--gun 10]
python texniki/brif_melumat.py
python texniki/ofis_ekrani.py [--brif]
```

Yoxlamalar:

```text
python texniki/poct/test_poct.py
python texniki/redmine/test_redmine.py
python texniki/redmine/test_redmine_hecm.py
python texniki/portal/test_portal.py
python texniki/test_ofis.py
python texniki/test_adlar.py
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/test-env-qoruma.ps1
```

## Yeni adapter əlavə etmək

1. Ayrıca qovluq (`texniki/<ad>/`), test rejimi (`test-data/<ad>/`) və real rejim; rejim `.env`-dən.
2. Yalnız oxumaq. Yazma/göndərmə kodu yoxdur — `test_<ad>.py` bunu kodun mətnində yoxlayır (bax: `test_redmine.py`).
3. Ünvan və hesab adı `.env`-də, sirr Credential Manager-də.
4. `.claude/settings.json`-a yalnız lazımi komandalar üçün `allow`.
