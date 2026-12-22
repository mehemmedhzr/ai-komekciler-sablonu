# Təhvil şablonu — başqa birinə qurmaq üçün yoxlama siyahısı

Köməkçiləri başqa bir rəhbərə quranda (qurulumu edən — **Q**, köməkçilərin sahibi — **S**). Hər bəndi işarələyin. 🔒 — sirrə aid addım, **yalnız S** edir; Q ekrana baxmır, şifrə/açarı soruşmur.

## 0. Təhvildən əvvəl (Q)

- [ ] S-in Claude planı **Pro və ya yüksəkdir** (S → Settings → Billing).
- [ ] Qurumun İT/təhlükəsizlik xidməti razıdır: Python, Git, Claude tətbiqi quraşdırılır; mail və sənəd mətni Anthropic-ə emal üçün göndərilir; lazım olsa `claude.ai`, `api.anthropic.com` ünvanlarına giriş; kompüterin yuxu rejimi "Never".
- [ ] Bilinir: Exchange EWS ünvanı, istifadəçi adı formatı (`<DOMEN>\ad.soyad`), Redmine ünvanı (varsa), daxili portalların ünvanları (varsa).
- [ ] S-dən materiallar alınıb (sirr olmadan!):
  - [ ] VIP siyahısı (ad, vəzifə, mail);
  - [ ] şöbələr, müdirlər, hesabatın haradan və hansı gün gəldiyi; portal ilə hesabat verən işçilərin siyahısı;
  - [ ] imza, müraciət formaları, 2–3 tipik cavab (adlar dəyişdirilmiş);
  - [ ] həftəlik hesabatın bir nümunəsi (şablon üçün);
  - [ ] sektor və xəbər mənbələri;
  - [ ] departamentin sistemləri, layihələri, prioritetləri;
  - [ ] qadağan zonalar (hansı sistemlərə heç vaxt girilməməli);
  - [ ] ofis ekranının səviyyəsi: `qisa` (yalnız saylar) və ya `orta` (+ mövzular və adlar claude.ai-də saxlanılır).
- [ ] Bütün testlər öz kompüterinizdə keçir (`README.md` → Tests).
- [ ] İnternetsiz quraşdırma lazımdırsa: paketlər `texniki/paketler/SIYAHI.md`-yə görə rəsmi mənbədən yüklənib, **hash və imza yoxlanılıb**, cədvəl doldurulub.
- [ ] Köçürüləcək qovluqda **yoxdur**: `texniki/.env`, `netice/`, `vezziyet/`, `giris/` içindəkilər, sizin test qaralamalarınız.

## 1. Proqramlar (Q, S-in kompüterində)

- [ ] Python 3.13 64-bit, "Add to PATH" → `python --version`.
- [ ] Git → `git --version`; bu repo üçün `git config user.name` / `user.email` S-in adı ilə.
- [ ] Claude tətbiqi.
- [ ] 🔒 S Claude-a öz hesabı ilə daxil olur.
- [ ] Qovluq yerindədir, Claude → Code → Open folder.
- [ ] Qoruma testi: `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/test-env-qoruma.ps1` → "33 halin hamisi qaydasindadir".

## 2. Bilik və qurulum (Q + S)

- [ ] `/qurulum` → testlər keçir, ofis ekranı yaranır, iki cədvəlli tapşırıq var.
- [ ] `bilik/qurum.md`, `vip-siyahi.md`, `uslub.md`, `radar.md`, `portallar.md`, `sablonlar/heftelik-hesabat.md` S-in materialları ilə doldurulub; **"Nümunə Qurum" məlumatı qalmayıb** (`[DOLDURULACAQ` qalanlar qeyd olunub).
- [ ] `bilik/ofis-ekrani.md` → `Səviyyə:` S-in seçimi.

## 3. Qoşulmalar

- [ ] `qurasdir-paketler.bat` → "hamısı qaydasındadır".
- [ ] `texniki/.env` (Q `.env.example`-dan qurur, **şifrəsiz**): `POCT_REJIMI=ews`, Exchange ünvanı, istifadəçi, mail.
- [ ] 🔒 S: `sifreni-yaz.bat`.
- [ ] `/poct` real mailləri göstərir; sınaq qaralaması **yalnız Qaralamalar qovluğunda** görünür, heç nə göndərilmir.
- [ ] Redmine varsa: `.env`-də `REDMINE_REJIMI=api`, `REDMINE_URL`; status ID-ləri yoxlanılıb (`REDMINE_AKTIV_STATUSLAR`).
- [ ] 🔒 S: Redmine API açarı → `acari-yaz.bat`. `/tapsiriqlar` işləyir.
- [ ] Portal varsa: `bilik/portallar.md` → `Rejim: brauzer`, ünvan, oxuma ayarı; S-in hesabı ilə daxili brauzerdə bir dəfə sınanıb, heç bir düyməyə basılmayıb.

## 4. Kompüter və telefon

- [ ] Claude: **Keep computer awake**, **Run on startup**; Windows yuxu rejimi "Never".
- [ ] 🔒 S telefonda Claude-a daxil olur, bildirişlərə icazə verir.
- [ ] Remote Control açıq, yalnız bu qovluq seçilib ("sessions with no folder" söndürülü).
- [ ] "Səhər brifi" → Run now: brif faylı yarandı, ofis ekranı yeniləndi, telefona bildiriş gəldi (yalnız saylar).
- [ ] Ofis ekranının linki S-in telefonunda açılır; **heç kimlə paylaşılmayıb**.

## 5. Təmizlik və təhvil

- [ ] Q-nun test məlumatları silinib (`netice/`, `vezziyet/`, test qaralamaları); Q-nun hesabındakı sınaq səhifələri və tapşırıqları silinib.
- [ ] S-ə `OXU-MENI.md` və `SECURITY.md` göstərilib: göndərmə yoxdur, "⚠️ Şübhəli" nə deməkdir, köməkçini necə dəyişmək/söndürmək.
- [ ] S-in suallarına görə ilk 2 həftədə qaydalar düzəldilir.
