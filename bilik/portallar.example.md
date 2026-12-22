<!-- NÜMUNƏ (uydurma "Nümunə Qurum"). İşlək fayl: bilik/portallar.md (git-ə düşmür). -->

# Daxili portallar — necə oxunur

API-si olmayan daxili portallar **yalnız daxili brauzerlə, yalnız oxumaq üçün** açılır.
Ümumi qayda və skript: `texniki/portal/` (`oxu.js` — brauzerdə işlədilən oxuma skripti, `portal.py` — test rejimi).

## Həftəlik hesabatlar

- **Rejim:** test
  (`test` — `python texniki/portal/portal.py test`; `brauzer` — real portal, aşağıdakı ünvanla)
- **Ünvan:** https://portal.numune.test/hesabatlar
- **Kim istifadə edir:** Həftəlik hesabatçı (`agentler/hesabatci.md`)
- **Oxuma ayarı** (`oxu.js` üçün; brauzerdə skriptdən əvvəl belə verilir):

  ```js
  globalThis.__PORTAL_AYAR__ = { setir: "table#hesabatlar tbody tr", sutunlar: ["tarix", "isci", "bolme", "metn", "status"] };
  ```

- **İcazə verilən hərəkətlər:** səhifəni açmaq, aşağı sürüşdürmək, `oxu.js`-i işlətmək. Səhifələmə linkinə keçmək — yalnız "Növbəti" (oxumaq üçün).
- **Qadağan:** "Təsdiqlə", "Əlavə et", "Export et", "Sil" və istənilən başqa düymə; formaya yazmaq; başqa bölməyə keçmək.
- **Giriş səhifəsi çıxarsa:** dayan, "portala giriş lazımdır" de. Şifrə soruşma, yazma — rəhbər özü daxil olur.

## Yeni portal necə əlavə olunur (proqramçı üçün)

1. Portalda rəhbərin hesabı ilə səhifəni açın, cədvəlin seçicisini (CSS selector) və sütunların sırasını tapın.
2. Yuxarıdakı kimi yeni bölmə yazın (ünvan, rejim, oxuma ayarı, icazə verilən və qadağan hərəkətlər).
3. Test üçün səhifənin quruluşunu təkrarlayan uydurma HTML-i `texniki/test-data/portal/`-ə qoyun və `python texniki/portal/test_portal.py` işlədin.
4. Portal ünvanlarını koda yazmayın — yalnız bu faylda.
