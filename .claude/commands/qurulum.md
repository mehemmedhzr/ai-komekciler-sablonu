---
description: Bir dəfə — bilik fayllarını yoxla, testləri işlət, ofis ekranını və cədvəlli tapşırıqları bu hesabda yarat.
---

# /qurulum — rəhbərin Claude hesabında bir dəfə işlədilir

Bax: `QURASDIRMA.md`. Sirlərə (şifrə, API açarı, `texniki/.env`) toxunma, onları soruşma. Hər addımdan sonra nəticəni bir sətirlə yaz; alınmayan addımda dayan və səbəbi de.

1. **Bilik faylları:** `bilik/` qovluğunda `qurum.md`, `vip-siyahi.md`, `uslub.md`, `portallar.md`, `radar.md` yoxdursa — hər birini `*.example.md`-dən köçür (məzmunu dəyişmədən). Hansılarının hələ "Nümunə Qurum" məlumatı ilə olduğunu de: rəhbər onları öz məlumatı ilə doldurmalıdır.
2. **Yoxlama:** `python texniki/poct/test_poct.py`, `python texniki/redmine/test_redmine.py`, `python texniki/portal/test_portal.py`, `python texniki/test_ofis.py` — hamısı "qaydasındadır" deməlidir.
3. **Ofis ekranı (yeni səhifə):**
   a. `python texniki/ofis_ekrani.py` (`netice/ofis/data.json` yaranır; brif hələ yoxdursa boş göstərilir — normaldır).
   b. `guide` (topic: pages) oxu, sonra `publish_files` ilə **yeni** artifact yarat: title "Ofis ekranı", icon "dashboard", files: `texniki/ofis/index.html` → `index.html`, `netice/ofis/data.json` → `data.json` (tam yollarla). Heç kimlə paylaşma.
   c. Ünvanı və slug-ı `bilik/ofis-ekrani.md`-də ("Ünvan:", "Slug:" sətirləri) yaz.
4. **Cədvəlli tapşırıqlar** (`create_scheduled_task`; bu qovluq, Auto rejim):
   - `komekciler-seher-brifi` — ad "Səhər brifi", cron `30 9 * * 1-5`, prompt = `texniki/cedvel/seher-brifi.md`-in mətni olduğu kimi. Qənaət üçün daha ucuz model seçmək olar.
   - `komekciler-sektor-radari` — ad "Sektor radarı", cron `0 9 * * 1`, prompt = `texniki/cedvel/sektor-radari.md`-in mətni olduğu kimi.
   Eyni adlı tapşırıq artıq varsa, yenisini yaratma — bunu de.
5. **Sınaq:** "Səhər brifi"ni bir dəfə Run now ilə işə sal (`run_scheduled_task`). Bitəndə yoxla: brif `netice/brif/`-də var, ofis ekranında "Yeniləndi" vaxtı yenidir. Nəticəni 3–4 sətirlə de.

Sonda xatırlat: "Səhifə yalnız sizə görünür, heç kimlə paylaşmayın."
