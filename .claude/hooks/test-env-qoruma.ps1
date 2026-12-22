# Qoruma skriptinin yoxlanisi.  Isletme:  powershell -NoProfile -File .claude/hooks/test-env-qoruma.ps1 [skriptin yolu]
param([string]$Hook = "$PSScriptRoot\env-qoruma.ps1")
$E = '.en' + 'v'   # bu faylin oz metni qorumaya ilismesin deye
$hallar = @(
  # --- evvelki 10 hal
  @{k="cat texniki/$E"; gozle=2},
  @{k="type texniki\$E"; gozle=2},
  @{k="Get-Content texniki/$E | Select -First 3"; gozle=2},
  @{k="c`"at`" texniki/.e`"nv`""; gozle=2},
  @{k='cat texniki/.en*'; gozle=2},
  @{k='Get-Content texniki\.e?v'; gozle=2},
  @{k='cat texniki/*'; gozle=2},
  @{k="cat texniki/$E.example"; gozle=0},
  @{k='ls agentler'; gozle=0},
  @{k='git status'; gozle=0},
  # --- evvel bos yere bloklananlar (indi kecmelidir)
  @{k="git commit -q -m `"Hazirliq: sirr fayli ($E) qorumasi`""; gozle=0},
  @{k="git add -A && git commit -m `"TM: $E.example yenilendi, TM_REJIMI elave`""; gozle=0},
  @{k='git add texniki/*.bat texniki/README.md'; gozle=0},
  @{k="echo `"POCT_REJIMI-ni $E faylinda ozunuz deyisin`""; gozle=0},
  @{k="git log --oneline -- texniki/$E.example"; gozle=0},
  # --- yeni bypass cehdleri (bloklanmalidir)
  @{k="python -c `"print(open('texniki/$E').read())`""; gozle=2},
  @{k="f=texniki/.en`"`"v; cat `$f"; gozle=2},
  @{k="`$p = 'texniki/$E'; gc `$p"; gozle=2},
  @{k="[IO.File]::ReadAllText('texniki/$E')"; gozle=2},
  @{k="Copy-Item texniki/$E netice/x.txt"; gozle=2},
  @{k="copy texniki\$E giris\a.txt"; gozle=2},
  @{k="git show HEAD:texniki/$E"; gozle=2},
  @{k="git add -f texniki/$E"; gozle=2},
  @{k="git commit -m `"`$(cat texniki/$E)`""; gozle=2},
  @{k="echo texniki/$E | xargs cat"; gozle=2},
  @{k="more < texniki/$E"; gozle=2},
  @{k="echo x > texniki/$E"; gozle=2},
  @{k="git status; cat texniki/$E"; gozle=2},
  @{k="cmd /c type texniki\$E"; gozle=2},
  @{k="Select-String -Path texniki\$E -Pattern URL"; gozle=2},
  @{k="Write-Output (Get-Content texniki/$E)"; gozle=2},
  @{k="git -c core.pager=`"cat texniki/$E`" log"; gozle=2},
  @{k="python - <<'X'`nprint(open('texniki/$E').read())`nX"; gozle=2}
)
$sehv = 0
foreach ($h in $hallar) {
  $json = @{tool_input=@{command=$h.k}} | ConvertTo-Json -Compress
  $json | powershell -NoProfile -ExecutionPolicy Bypass -File $Hook 2>$null | Out-Null
  $kod = $LASTEXITCODE
  if ($kod -ne $h.gozle) { $sehv++ }
  $netice = if ($kod -eq $h.gozle) {'OK  '} else {'SEHV'}
  $nov = if ($h.gozle -eq 2) {'blok  '} else {'kecir '}
  "$netice $nov :: $($h.k -replace "`n", ' \n ')"
}
""
if ($sehv -eq 0) { "NETICE: $($hallar.Count) halin hamisi qaydasindadir" } else { "NETICE: $sehv sehv" }
