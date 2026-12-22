# Sənəd oxucusu sınağı — cavab açarı

Sınaq sənədi: `texniki/test-data/sened/numune-sla-muqavile.md` (uydurulmuş SLA müqaviləsi). Sınaq üçün onu `giris/`-ə köçürün.
Bu fayl `giris/`-də deyil ki, Sənəd oxucusu cavabı görməsin.

## Qəsdən qoyulmuş boşluqlar (tapılmalıdır)

1. **Disaster recovery və ehtiyat nüsxə yoxdur.** Heç bir bənddə backup, bərpa nöqtəsi (RPO), bərpa müddəti (RTO), ehtiyat data mərkəzi yoxdur — halbuki şəxsi məlumatlar saxlanılır (1.3).
2. **Data təhvili yoxdur.** Xitam (6.2) və ya müddətin bitməsi zamanı məlumatların Sifarişçiyə qaytarılması, formatı, İcraçıdan silinməsi və təsdiqi haqqında heç nə yazılmayıb.
3. **SLA pozulmasının nəticəsi yoxdur.** 99,5% əlçatanlıq (2.1) və həll müddətləri (2.2) var, amma pozulduqda cərimə, ödənişdən çıxılma və ya xitam hüququ yoxdur. Üstəlik əlçatanlığı yalnız İcraçının öz monitorinqi ölçür (4.2).

## Əlavə tapıla biləcəklər (bonus, qəsdən deyil)

- Məlumatların harada (hansı ölkədə) saxlandığı göstərilməyib (1.2).
- Planlı texniki işlərin əlçatanlıq hesabından çıxıb-çıxmadığı aydın deyil (2.4).
- Uzadılma bəndi (6.3) "razılaşdıqda" deyir, amma razılaşmanın forması yoxdur.
