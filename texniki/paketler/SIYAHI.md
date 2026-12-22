# Quraşdırma paketləri — rəsmi ünvanlar və yoxlama qaydası

Bu qovluqda **binar fayl saxlanılmır** (git-ə düşmür). İnternetsiz quraşdırma lazımdırsa, faylları aşağıdakı **rəsmi** ünvanlardan özünüz yükləyin, hash-i yoxlayın və bu qovluğa qoyun.

## Nə lazımdır

| Proqram | Versiya | Rəsmi yükləmə | Rəsmi hash haradadır |
| --- | --- | --- | --- |
| Python | 3.13.x, Windows 64-bit installer | https://www.python.org/downloads/windows/ | Yükləmə səhifəsindəki fayl siyahısı (SHA-256 / Sigstore); həmçinin `https://www.python.org/api/v2/downloads/release_file/` |
| Node.js (Claude Code terminalı üçün) | 22.x LTS, `.msi` x64 | https://nodejs.org/dist/latest-v22.x/ | Həmin qovluqdakı `SHASUMS256.txt` (imzalı: `SHASUMS256.txt.sig`) |
| Git for Windows | ən son, 64-bit | https://github.com/git-for-windows/git/releases | GitHub buraxılış səhifəsində hər faylın `sha256` dəyəri |
| Claude Code (terminal) | ən son | `npm pack @anthropic-ai/claude-code` və `npm pack @anthropic-ai/claude-code-win32-x64` (registry.npmjs.org) | `npm view @anthropic-ai/claude-code dist.integrity` (və win32-x64 paketi üçün eyni) |
| Claude desktop tətbiqi | ən son | https://claude.ai/download | — (imzası: Anthropic) |
| Python paketləri (`.whl`) | `texniki/poct/requirements.txt`-dəki versiyalar | `python -m pip download -r texniki\poct\requirements.txt -d texniki\paketler --only-binary=:all: --platform win_amd64 --python-version 3.13` | PyPI: hər paketin səhifəsində "Download files" → "view hashes" |

## Yoxlanılmış nümunə: Python 3.13.17

Windows üçün 3.13 seriyasının **son quraşdırıcısı** (3.13.18 yalnız mənbə kodu ilə buraxılıb).

| Fayl | Rəsmi ünvan | Ölçü | SHA-256 |
| --- | --- | --- | --- |
| `python-3.13.17-amd64.exe` | https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe | 29 941 280 bayt | `5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190` |

Hash python.org-un dərc etdiyi dəyərlə müqayisə olunub; imza: Python Software Foundation (`Valid`). Yükləyəndən sonra özünüz də yoxlayın (aşağıdakı qayda) — dəyər simvol-simvol eyni olmalıdır.

## Hash necə yoxlanılır (PowerShell)

```powershell
Get-FileHash .\texniki\paketler\<fayl> -Algorithm SHA256
```

Nəticəni rəsmi mənbədəki dəyərlə **simvol-simvol** müqayisə edin. Uyğun gəlmirsə — faylı silin və istifadə etməyin.

İmzanı da yoxlayın (`.exe` və `.msi`):

```powershell
Get-AuthenticodeSignature .\texniki\paketler\<fayl> | Format-List Status, SignerCertificate
```

`Status` = `Valid` olmalı, imzalayan: Python Software Foundation / OpenJS Foundation / Git for Windows layihəsi.

npm paketi üçün: `npm pack` çıxışındakı `integrity` dəyəri `npm view ... dist.integrity` ilə eyni olmalıdır.

## İnternetsiz quraşdırma

- Python paketləri: `texniki\qurasdir-paketler.bat` (`.whl` faylları varsa internetsiz, yoxdursa PyPI-dan).
- Claude Code (Node.js quraşdırıldıqdan sonra, bu qovluqda):

  ```powershell
  npm install -g --offline .\anthropic-ai-claude-code-win32-x64-<versiya>.tgz .\anthropic-ai-claude-code-<versiya>.tgz
  ```

## Öz siyahınız

Faylları hazırlayandan sonra bu cədvəli doldurun (yalnız bu fayl git-ə düşür):

| Fayl | Versiya | Ölçü (bayt) | SHA-256 | Mənbə, yoxlama tarixi |
| --- | --- | --- | --- | --- |
| | | | | |
