<!-- NÜMUNƏ (uydurma "Nümunə Qurum"). İşlək fayl: bilik/qurum.md (git-ə düşmür). Bu faylı həmin adla köçürüb öz məlumatınızla doldurun. -->

# Qurum — departament, şöbələr, rollar

## Rəhbər (köməkçilərin sahibi)

- **Ad, soyad:** Rüstəm Nümunəzadə
- **Vəzifə:** İnformasiya texnologiyaları departamentinin müdiri
- **Qurum:** Nümunə Qurum
- **Sahə:** dövlət qurumu, İKT
- **Mail ünvanı:** rustem.numunezade@numune.test

## Şöbələr

| Şöbə | Müdir | Hesabat haradan gəlir | Qeyd |
| --- | --- | --- | --- |
| Data şöbəsi | Kamal Sınaqov (kamal.sinaqov@numune.test) | mail | müdir işçilərindən yığır, mail ilə göndərir |
| Şəbəkə şöbəsi | Rəşad Nümunəli (resad.numuneli@numune.test) | mail | müdir işçilərindən yığır, mail ilə göndərir |
| Proqram təminatı şöbəsi (PTŞ) | müdiri yoxdur | portal | hər işçi öz hesabatını portalda verir; rəhbər şöbə adından icmallaşdırır |

- Həftəlik hesabatın adətən gəldiyi gün: cümə
- Portal ilə hesabat verən işçilər (PTŞ): Leyla Təcrübəli, Orxan Sınamalı, Aynur Qəlibli

## Hesabat axını

1. Şöbə hesabatları gəlir (mail və ya portal — yuxarıdakı cədvəl).
2. Portal hesabatları şöbə adından bir icmala çevrilir.
3. Hamısı **departament hesabatına** birləşdirilir (şablon: `sablonlar/`).
4. Rəhbər qaralamanı yoxlayır və özü göndərir.

## İş alətləri

| Alət | Nə üçün | Qeyd |
| --- | --- | --- |
| Microsoft Exchange (lokal server, EWS) | poçt, təqvim | |
| Redmine | tapşırıqlar | yalnız daxili şəbəkədən |
| Daxili portal (API yoxdur) | həftəlik hesabatlar | yalnız brauzerlə, bax `bilik/portallar.md` |
| İş kompüteri (Windows) | fayllar | |
| Telefon | bildirişlər, uzaqdan idarə | Claude tətbiqi |

## Sistemlər, layihələr və prioritetlər

Sektor radarı "Bizə necə toxunur" hissəsi üçün, digər köməkçilər isə kontekst üçün bu bölməni istifadə edir.

| Sistem / layihə | Nə üçündür | Məsul şöbə |
| --- | --- | --- |
| E-müraciət portalı | vətəndaş müraciətlərinin qəbulu | PTŞ |
| Daxili şəbəkə və VPN | işçilərin və podratçıların girişi | Şəbəkə şöbəsi |
| Data anbarı və analitik panellər | hesabatlar, statistika | Data şöbəsi |

Prioritetlər (2027):
1. Firewall və VPN infrastrukturunun yenilənməsi.
2. E-müraciət portalının mobil versiyası.
3. Ehtiyat nüsxə və bərpa planının sınağı.

## Qadağan

- Elektron sənəd dövriyyəsi sistemi — heç vaxt.
- Messencerlər (WhatsApp, Teams və s.) — giriş yoxdur.
