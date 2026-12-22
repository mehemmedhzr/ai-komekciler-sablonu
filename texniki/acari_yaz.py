"""
Redmine API açarını Windows Credential Manager-ə yazır.
Bunu acari-yaz.bat işə salır. Açar ekranda görünmür, heç bir fayla yazılmır.

Açarı haradan almaq: Redmine-da sağ yuxarıda "Mənim hesabım" (My account) -> sağda "API access key" -> "Show".
"""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "redmine"))

try:
    import keyring
except ImportError:
    print("XƏTA: keyring quraşdırılmayıb. Əvvəlcə texniki\\qurasdir-paketler.bat faylını işə salın.")
    sys.exit(1)

from redmine import KEYRING_ISTIFADECI, KEYRING_XIDMETI  # noqa: E402

print("Redmine API açarını yapışdırın (Ctrl+V) və Enter basın.")
print("Yazanda ekranda heç nə görünməyəcək.")
a1 = getpass.getpass("API açarı: ").strip()
a2 = getpass.getpass("Açarı təkrar yapışdırın: ").strip()
if not a1:
    print("Açar boşdur. Heç nə yazılmadı.")
    sys.exit(1)
if a1 != a2:
    print("Açarlar eyni deyil. Heç nə yazılmadı. Yenidən cəhd edin.")
    sys.exit(1)

keyring.set_password(KEYRING_XIDMETI, KEYRING_ISTIFADECI, a1)
del a1, a2
print()
print(f"Hazırdır. Açar Windows Credential Manager-də saxlanıldı: '{KEYRING_XIDMETI}'")
print("Silmək və ya dəyişmək üçün: İdarəetmə paneli > Credential Manager > Windows Credentials.")
