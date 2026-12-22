"""
Exchange şifrəsini Windows Credential Manager-ə yazır.
Bunu sifreni-yaz.bat işə salır. Şifrə ekranda görünmür, heç bir fayla yazılmır.
"""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "poct"))

try:
    import keyring
except ImportError:
    print("XƏTA: keyring quraşdırılmayıb. Əvvəlcə texniki\\qurasdir-paketler.bat faylını işə salın.")
    sys.exit(1)

from poct import KEYRING_XIDMETI, ayarlari_oxu  # noqa: E402

istifadeci = ayarlari_oxu().get("EXCHANGE_USER", "").strip()
if istifadeci:
    print(f"İstifadəçi (ayar faylından): {istifadeci}")
else:
    istifadeci = input("İstifadəçi adı (məs. DOMEN\\ad.soyad): ").strip()
    if not istifadeci:
        print("İstifadəçi adı boşdur. Dayandırıldı.")
        sys.exit(1)

print("Şifrəni yazın (yazanda ekranda heç nə görünməyəcək) və Enter basın.")
s1 = getpass.getpass("Şifrə: ")
s2 = getpass.getpass("Şifrəni təkrar yazın: ")
if not s1:
    print("Şifrə boşdur. Heç nə yazılmadı.")
    sys.exit(1)
if s1 != s2:
    print("Şifrələr eyni deyil. Heç nə yazılmadı. Yenidən cəhd edin.")
    sys.exit(1)

keyring.set_password(KEYRING_XIDMETI, istifadeci, s1)
del s1, s2
print()
print(f"Hazırdır. Şifrə Windows Credential Manager-də saxlanıldı: '{KEYRING_XIDMETI}' / {istifadeci}")
print("Silmək və ya dəyişmək üçün: İdarəetmə paneli > Credential Manager > Windows Credentials.")
