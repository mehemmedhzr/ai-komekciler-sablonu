# Ofis ekranı — ayarlar

Ofis ekranı claude.ai-də şəxsi səhifədir (artifact). Telefonda və istənilən kompüterdə açılır, iş kompüteri sönülü olanda da son vəziyyəti göstərir. Səhifəni `/qurulum` komandası yaradır (bax: `QURASDIRMA.md`).

## Səviyyə

Səviyyə: qisa

| Səviyyə | Səhifədə nə görünür |
| --- | --- |
| `qisa` | Yalnız saylar (təcili, cavab gözləyən, görüş, gecikən və s.), köməkçi kartları (son işləmə vaxtı), radar |
| `orta` | `qisa` + mail mövzuları və göndərənlər, son tarixlər, görüş mövzuları, tapşırıq adları |

Dəyişmək üçün yuxarıdakı `Səviyyə:` sətrində `qisa` və ya `orta` yazın. `orta`-da mail mövzuları və adlar claude.ai-də saxlanılır — qurumun qaydalarına uyğun olduğunu əvvəlcə yoxlayın.

**Heç bir səviyyədə səhifəyə düşmür:** qaralamaların mətni, mailin tam mətni, şifrə və açarlar, portal hesabatlarının məzmunu (hesabatdan yalnız başlıq, bölmələr və "Çatışmayanlar").

## Səhifə

- Ünvan: [DOLDURULACAQ: /qurulum yazır]
- Slug: [DOLDURULACAQ: /qurulum yazır]
- **Paylaşılmır.** Səhifə yalnız sahibinə görünür; heç kimlə paylaşılmamalıdır (bax: `CLAUDE.md`).

## Necə yenilənir (köməkçi üçün)

Brif, radar və hesabat işləyəndən sonra — **bir dəfə**, işin sonunda:
1. `python texniki/ofis_ekrani.py` (səhər brifində isə `--brif` ilə, bax `agentler/bas-komekci.md`) — `netice/ofis/data.json` yazılır (səviyyəyə görə süzülmüş). Bütün saylar proqramda bir dəfə hesablanır və yoxlanılır; `"ok": false` gəlsə — səhifəni **yeniləmə**, səbəbi nəticədə yaz.
2. Yuxarıdakı slug hələ `[DOLDURULACAQ`-dırsa — səhifə yoxdur: bu addımları burax, nəticədə "Ofis ekranı hələ yaradılmayıb (/qurulum)" yaz.
3. `get_artifact` (slug yuxarıda) → cari `version`.
4. `publish_files`: `slug` yuxarıdakı, `base_version` = həmin version, `files`: yalnız `{"as": "data.json", "path": "<layihə qovluğunun tam yolu>\\netice\\ofis\\data.json"}`. `title`, `icon`, `mode` vermə (`index.html` dəyişmir).
5. Conflict olsa — `get_artifact` ilə yenidən version al və bir dəfə təkrarla. Yenə alınmasa: nəticədə "Ofis ekranı yenilənmədi: <səbəb>" yaz.

**Qadağan:** səhifəni paylaşmaq, `data.json`-a əl ilə mətn əlavə etmək (yalnız proqramın yazdığı fayl), `index.html`-i dəyişmək (yalnız proqramçı, `texniki/ofis/index.html`).
