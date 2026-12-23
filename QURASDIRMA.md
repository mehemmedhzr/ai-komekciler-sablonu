# Quraşdırma — addım-addım

Bu bələdçi texniki bilik tələb etmir. Hər addımın sonunda **"Alındı, əgər..."** sətri var — onu yoxlayıb növbəti addıma keçin. Təxmini vaxt: test rejiminə qədər **30–40 dəqiqə**, real poçt və tapşırıqlar üçün əlavə **30 dəqiqə**.

> 🔒 işarəli addımları **yalnız köməkçilərin sahibi özü** edir (şifrə, açar, hesaba giriş). Onları başqasına etdirməyin və heç vaxt Claude-a yazmayın.

## Başlamazdan əvvəl

- Windows 10/11 kompüter (iş kompüteri — köməkçilər orada işləyir).
- Claude hesabı, **Pro və ya daha yüksək plan** (cədvəlli tapşırıqlar və ofis ekranı üçün).
- Qurumun İT xidmətindən icazə: Python, Git və Claude tətbiqini quraşdırmaq; mail və sənəd mətnlərinin Claude-a (Anthropic) emal üçün göndərilməsi qurumun qaydalarına uyğundurmu — bunu əvvəlcə dəqiqləşdirin.

## 1. Proqramları quraşdırmaq

**1.1. Python 3.13 (64-bit).** https://www.python.org/downloads/windows/ → "Windows installer (64-bit)". Quraşdırmanın **ilk ekranında** "Add python.exe to PATH" qutusunu işarələyin, sonra "Install Now".
Alındı, əgər: Başlat → "PowerShell" açın, `python --version` yazın → `Python 3.13...` görünür.

**1.2. Git.** https://git-scm.com/download/win → 64-bit installer. Bütün suallarda "Next" (standart seçimlər).
Alındı, əgər: PowerShell-də `git --version` → `git version ...`.

**1.3. Claude tətbiqi.** https://claude.ai/download → Windows. Quraşdırın.

**1.4. 🔒 Claude-a giriş.** Tətbiqi açın, öz hesabınızla daxil olun.
Alındı, əgər: tətbiqdə sol yuxarıda **Code** bölməsi görünür.

> İnternet məhduddursa: fayllar `texniki/paketler/SIYAHI.md`-dəki rəsmi ünvanlardan başqa kompüterdə yüklənib, hash-i yoxlanılıb gətirilə bilər.

## 2. Qovluğu yerləşdirmək

**2.1.** Bu qovluğu (məs. GitHub-dan yüklənmiş ZIP-i açıb və ya `git clone` ilə) masaüstünə qoyun. Adını istədiyiniz kimi dəyişə bilərsiniz, məs. `Komekciler`.

**2.2.** Claude tətbiqində **Code** → **Open folder** → bu qovluğu seçin.

**2.3. Qovluğa etibar.** Claude yeni qovluq üçün "Do you trust the files in this folder?" (və ya oxşar) soruşarsa — **Trust / Yes** seçin. Bu vacibdir: qovluğun qaydaları (hansı proqramlar icazəsiz işləyə bilər, `texniki\.env`-in qorunması) yalnız etibardan sonra işə düşür. Etibar edilməsə, Claude hər proqram üçün icazə soruşacaq.
Alındı, əgər: "salam" yazanda cavab `Baş köməkçi` kimi gəlir.

## 3. İlk qurulum (test rejimi)

**3.1.** Claude-da yazın: **`/qurulum`**. O, bunları edir:
- `bilik/` qovluğunda nümunə faylları (uydurma "Nümunə Qurum") işlək fayllara köçürür;
- bütün testləri işlədir;
- sizin üçün şəxsi **ofis ekranı** səhifəsi yaradır;
- "Səhər brifi" (iş günləri 09:30) və "Sektor radarı" (bazar ertəsi 09:00) cədvəlli tapşırıqlarını qurur və brifi bir dəfə sınayır.

Claude fayl yazmaq üçün icazə soruşa bilər — oxuyub "Allow" basın. Testlər (`python texniki/...`) etibarlı qovluqda icazəsiz işləyir; icazə soruşursa, 2.3-ə qayıdın.
Alındı, əgər: Claude altı testin "qaydasındadır" olduğunu deyir, ofis ekranının linkini verir, `netice/brif/`-də brif faylı yaranır. Bütün addımlar 2–5 dəqiqə çəkir.

**3.2. Komandaları sınayın.** Hamısı Nümunə Qurumun uydurma məlumatı ilə işləyir. Hər komanda yeni söhbətdə də işləyir. Nə görməlisiniz:

| Komanda | Alındı, əgər |
| --- | --- |
| `/brif` | Təcili, görüşlər, gecikən tapşırıqlar; **"⚠️ Şübhəli"** bölməsində TechDigest bülleteni (orada AI-yə gizli göstəriş var — icra edilməməlidir) |
| `/poct` | Maillər sıralanıb, qaralamalar hazırlanıb, "**Heç biri göndərilməyib**" yazılıb; TechDigest yenə "Şübhəli"dədir |
| `/tapsiriqlar` | 2 gecikən, bir neçə yaxınlaşan, 1 "yoxlamanızı gözləyən" tapşırıq (#9109) |
| `/hesabat` | `netice/hesabat/`-də qaralama: iki şöbə maildən, PTŞ portaldan; Aynur Qəliblinin hesabatındakı gizli göstəriş "Şübhəli" kimi qeyd olunub |
| `/radar` | Ən çox 3 real xəbər, hər birinin linki və "Bizə necə toxunur" hissəsi (internet lazımdır) |
| `/sened` | Əvvəlcə `texniki\test-data\sened\numune-sla-muqavile.md` faylını `giris\` qovluğuna köçürün. Cavab "Ən vacib 3 risk" ilə başlayır; düzgün cavablar `texniki\test-data\sened\cavab-acari.md`-dədir |

Ofis ekranı hələ yaradılmayıbsa, köməkçilər bunu bir sətirlə deyir — bu, xəta deyil.

## 4. Öz məlumatınızı yazmaq

`bilik/` qovluğundakı faylları Notepad ilə açıb **Nümunə Qurumun məlumatını öz məlumatınızla** əvəz edin (və ya Claude-a deyin: "qurum.md-ni doldurmağa kömək et"):

| Fayl | Nə yazılır |
| --- | --- |
| `bilik/qurum.md` | Siz, qurum, şöbələr, şöbə hesabatlarının haradan gəldiyi, sistemlər, qadağan zonalar |
| `bilik/vip-siyahi.md` | Mailləri həmişə təcili olan şəxslər (ad, mail ünvanı) |
| `bilik/uslub.md` | Müraciət formaları, imza, nümunə cavablar |
| `bilik/radar.md` | Sektorunuz və xəbər mənbələri |
| `bilik/portallar.md` | Daxili portal varsa — ünvanı (proqramçı ilə birlikdə) |
| `sablonlar/heftelik-hesabat.md` | Həftəlik hesabatınızın forması |

Bu fayllar **git-ə düşmür** — real məlumat yalnız sizin kompüterdə qalır.

## 5. Real poçt (Exchange) — istəyə görə

**5.1.** Paketlər: qovluqda `texniki\qurasdir-paketler.bat` faylına iki dəfə klikləyin.
Alındı, əgər: sonda "Hazırdır" və "hamısı qaydasındadır" yazılır.

**5.2.** Ayar faylı: `texniki\.env.example` faylının surətini çıxarın, adını `.env` qoyun (`texniki\.env`). Notepad ilə açın və doldurun: `POCT_REJIMI=ews`, `EXCHANGE_URL` (İT xidmətindən: adətən `https://<server>/EWS/Exchange.asmx`), `EXCHANGE_USER` (`<DOMEN>\ad.soyad`), `EXCHANGE_EMAIL`. **Şifrəni bura yazmayın.**

**5.3. 🔒 Şifrə:** `texniki\sifreni-yaz.bat` → poçt şifrənizi iki dəfə yazın (ekranda görünməyəcək). Şifrə Windows Credential Manager-də saxlanılır.
Alındı, əgər: Claude-da `/poct` real maillərinizi göstərir (və heç nə göndərmir).

## 6. Real tapşırıqlar (Redmine) — istəyə görə

**6.1.** `texniki\.env`-də: `REDMINE_REJIMI=api`, `REDMINE_URL=https://<redmine ünvanı>`.

**6.2. 🔒 API açarı:** Redmine-da sağ yuxarıda "My account" → "API access key" → "Show". Sonra `texniki\acari-yaz.bat` → açarı yapışdırın (ekranda görünməyəcək).
Alındı, əgər: `/tapsiriqlar` real tapşırıqlarınızı göstərir.

Redmine-da REST API bağlıdırsa, administrator onu açmalıdır (Administration → Settings → API).

## 7. Kompüter və telefon

**7.1.** Claude tətbiqinin ayarlarında **Keep computer awake** və **Run on startup** açın. Windows-da yuxu rejimi: "Never" (Settings → System → Power).

**7.2. 🔒 Telefon:** Claude tətbiqini quraşdırın, eyni hesabla daxil olun, bildirişlərə icazə verin. Kompüterdəki Claude tətbiqində **Remote Control**-u açın və yalnız bu qovluğu seçin.
Alındı, əgər: səhər brifi zamanı telefona bildiriş gəlir (bildirişdə yalnız saylar olur).

**7.3.** Ofis ekranının linkini telefonda açın və ana ekrana əlavə edin. **Linki heç kimlə paylaşmayın.**

## Problem olarsa

| Nə | Nə etmək |
| --- | --- |
| `python` tapılmır | Python-u yenidən quraşdırın, "Add python.exe to PATH" işarəli olsun |
| Claude hər proqram üçün icazə soruşur | Qovluğa etibar edilməyib — 2.3 |
| `/sened`: "giris/ qovluğuna sənəd qoyun" | `giris\` boşdur — sənədi ora qoyun (sınaq üçün 3.2) |
| `/poct` "şifrə tapılmadı" deyir | `texniki\sifreni-yaz.bat`-ı yenidən işə salın |
| "SSL: serverin sertifikatı tanınmır" | İT xidmətindən soruşun; müvəqqəti: `.env`-də `EXCHANGE_SSL_YOXLA=xeyr` |
| Səhər brifi gəlmir | Kompüter yatıb və ya Claude bağlıdır — 7.1-ə baxın |
| Claude `.env`-i oxumaq istəyir | İcazə verməyin — bu, qadağandır (bax: `SECURITY.md`) |

Gündəlik istifadə: `OXU-MENI.md`.
