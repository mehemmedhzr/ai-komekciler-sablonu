# OXU-MENI — Köməkçilər necə işləyir

## Bu nədir

Bu qovluq sizin **AI köməkçilər komandanızdır**. Claude desktop tətbiqinin **Code** bölməsində bu qovluğu açıb yazırsınız — sizə **Baş köməkçi** cavab verir. O, işi uyğun köməkçiyə ötürür və nəticəni qısa təqdim edir.

```text
Rəhbər  →  Baş köməkçi  →  Poçt köməkçisi
                         →  Həftəlik hesabatçı
                         →  Tapşırıq izləyicisi
                         →  Sektor radarı
                         →  Sənəd oxucusu
```

**Ən vacib qayda:** heç bir köməkçi mail göndərmir, silmir və portallarda heç nə dəyişmir. Hər şey **qaralama** qalır — siz baxıb özünüz göndərirsiniz.

Quraşdırma: `QURASDIRMA.md`. Təhlükəsizlik: `SECURITY.md`.

## Necə danışmaq

Sadə dillə yazın, məsələn:
- "Bu gün nə var?"
- "giris qovluğundakı müqaviləni oxu"
- "Həftəlik hesabatı hazırla"

Və ya qısa komandalar:

| Komanda | Nə edir |
| --- | --- |
| `/brif` | Səhər brifi: vacib maillər, görüşlər, tapşırıqlar (cədvəllə hər iş günü özü də gəlir) |
| `/poct` | Yeni vacib maillər və cavab qaralamaları |
| `/hesabat` | Həftəlik departament hesabatının qaralaması |
| `/tapsiriqlar` | Açıq, gecikən və yaxınlaşan tapşırıqlar |
| `/radar` | Sektorun ən vacib xəbərləri, ən çox 3 (cədvəllə hər bazar ertəsi) |
| `/sened` | `giris/` qovluğundakı sənədin xülasəsi və boşluqları |
| `/qurulum` | Bir dəfə: bilik faylları, testlər, ofis ekranı, cədvəlli tapşırıqlar |

> Qoşulmalar qurulana qədər hər şey **test rejimində** işləyir — uydurma "Nümunə Qurum"un mailləri, tapşırıqları və portal səhifəsi ilə.

## Nə harada yazılır

| Qovluq | İçində nə var |
| --- | --- |
| `agentler/` | Köməkçilər — hər biri bir fayl |
| `agentler/_sondurulub/` | Söndürülmüş köməkçilər (işləmir) |
| `bilik/` | Qurum, VIP siyahısı, yazı üslubu, portallar, radar ayarları, ofis ekranı |
| `sablonlar/` | Hesabat şablonu və s. |
| `giris/` | Oxunacaq sənədləri bura qoyun |
| `netice/` | Bütün nəticələr: brif, poçt, hesabat, radar, sənəd, tapşırıqlar |
| `texniki/` | Proqramçı hissəsi — **toxunmayın** |

## Köməkçini dəyişmək

Hər köməkçi `agentler/` qovluğunda sadə bir mətn faylıdır. İki yol var:

1. **Claude-a deyin**, məsələn:
   - "Poçt köməkçisi qaralamaları daha qısa yazsın."
   - "Sektor radarı 3 yox, 5 xəbər versin."
2. **Faylı özünüz açın** (Notepad və ya istənilən redaktor) və lazımi bölməni dəyişin. Bölmələr hər faylda eynidir: *Kimdir, Nə edir, Nə etmir, Mənbələri, Nəticəni haraya yazır, Necə yazır, Qeydlər*.

`bilik/` qovluğundakı faylları da eyni qaydada dəyişə bilərsiniz (məs. VIP siyahısına şəxs əlavə etmək, radarın sektorunu dəyişmək).

## Yeni köməkçi əlavə etmək

**Claude-a deyin:** "Yeni köməkçi yarat: rəsmi məktub yazıçısı. Mənim üslubumda rəsmi məktub qaralamaları yazsın, nəticəni `netice/mektub/`-a qoysun."

**Və ya özünüz** (5 dəqiqə):
1. `agentler/_sablon.md` faylının surətini çıxarın.
2. Adını dəyişin: `agentler/mektub-yazici.md` (latın hərfləri, ə/ş/ç/ü/ö/ı/ğ olmadan).
3. Bölmələri doldurun.
4. Hazırdır — Baş köməkçi onu avtomatik tanıyır.

Qısa komanda (`/mektub`) da istəyirsinizsə, Claude-a deyin: *"mektub-yazici üçün /mektub komandası yarat"*.

## Köməkçini söndürmək və yandırmaq

- **Söndürmək:** faylı `agentler/_sondurulub/` qovluğuna köçürün. Və ya Claude-a deyin: "Sektor radarını söndür."
- **Yandırmaq:** faylı geri `agentler/` qovluğuna köçürün və faylda `Status: aktiv` olduğunu yoxlayın.
- **Tamamilə silmək:** faylı silin. (Əvvəlcə söndürmək daha təhlükəsizdir — sonra fikrinizi dəyişə bilərsiniz.)

Söndürülmüş köməkçinin komandası işləmir — "söndürülüb" cavabı verir.

## Dəyişikliyi necə geri qaytarmaq

Qovluqdakı hər dəyişiklik yadda saxlanılır (git tarixçəsi). Səhv bir şey dəyişibsə, Claude-a deyin:

- **"Son dəyişikliyi geri qaytar."**
- **"Poçt köməkçisinin faylını dünənki vəziyyətinə qaytar."**
- **"Son bir həftədə nələr dəyişib, göstər."**

Claude geri qaytarmazdan əvvəl nəyin dəyişəcəyini göstərib təsdiqinizi alır. Bir dəyişiklikdən razı qaldıqdan sonra deyin: **"Dəyişiklikləri yadda saxla."**

> Nəticələr (`netice/`), sənədlər (`giris/`), real bilik faylları (`bilik/*.md`, nümunələrdən başqa) və ayarlar (`texniki/.env`) tarixçəyə düşmür.

## Telefondan və başqa kompüterdən necə işləmək

Köməkçilər **yalnız iş kompüterində** işləyir. Telefon və başqa kompüter sadəcə "pult"dur.

1. Telefonda (və ya başqa kompüterdə) **Claude** tətbiqini açın, **Code** bölməsinə keçin.
2. Yeni tapşırıq başlayanda **iş kompüterini** seçin (Remote Control).
3. Adi qaydada yazın: "bu gün nə var?", `/brif`, `/radar` və s.

İşləməsi üçün iş kompüteri **oyaq** və orada **Claude tətbiqi açıq** olmalıdır. Səhər brifi və radar bildirişləri telefona avtomatik gəlir (telefonda Claude bildirişləri açıq olmalıdır). Bildirişdə yalnız saylar olur; toxunanda tam mətn açılır.

## Ofis ekranı

Bir səhifədə bu günün brifi, köməkçilərin kartları, tapşırıqlar, son radar və son hesabat. Səhifə claude.ai-dədir, ona görə **iş kompüteri sönülü olanda da** son vəziyyəti göstərir. Ünvanı `/qurulum` yaradır və `bilik/ofis-ekrani.md`-yə yazır.

- **Telefonda:** linki brauzerdə açın (Claude hesabınızla) və ya Claude tətbiqində **Artifacts** bölməsindən. Rahatlıq üçün ana ekrana əlavə edin.
- **Səhifəni heç kimlə paylaşmayın.** O, yalnız sizə görünür.
- Nə qədər məlumat göstərilsin — `bilik/ofis-ekrani.md`-də `Səviyyə:` sətri: `qisa` (yalnız saylar) və ya `orta` (+ mail mövzuları, tapşırıq adları). Qaralamalar və mailin tam mətni heç vaxt göstərilmir.

## İş kompüteri üçün vacib

- **Yuxu rejimi olmamalıdır.** Kompüter yatsa, köməkçilər işləmir və səhər brifi gəlmir.
- **Ekran kilidi olar.** Kompüteri kilidləyib gedə bilərsiniz.
- Claude tətbiqinin ayarlarında **Keep computer awake** və **Run on startup** açıq olsun.
- Kompüteri **söndürməyin** (yenidən başlatmaq olar).

## Başqa AI ilə dəyişmək

Fayllar adi Markdown mətnidir. Başqa şəxs və ya başqa AI aləti onları oxuyub dəyişə bilər. Yeganə şərt: bölmələrin adları və `Status:` sətri qalsın.

## Kömək lazımdırsa

Texniki problem (poçt qoşulmur, proqram xəta verir) — sistemi quraşdıran şəxsə müraciət edin. `texniki/README.md` proqramçı üçündür.
