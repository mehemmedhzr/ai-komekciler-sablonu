# .env qorumasi (2-ci versiya): Claude-un Bash/PowerShell komandalari ile sirr faylini
# OXUMASINI, KOCURMESINI, YAZMASINI bloklayir; fayl adinin metnde sadece cekilmesini bloklamir.
# Claude Code her Bash/PowerShell komandasindan evvel bu skripti isledir (.claude/settings.json -> hooks).
# Cixis kodu 2 = komanda bloklanir.
#
# Qayda: komandada sirr faylina isare (".env", ".e*", "texniki/*") varsa, komanda yalniz bu hallarda buraxilir:
#   - isare olan her hisse "zerersiz" komandadir: echo / Write-Output / Write-Host ve ya
#     git (show, cat-file, diff, grep, blame, archive, stash ... ve "add -f" xaric);
#   - komandada $(...), backtick, <( ), >( ) yoxdur;
#   - isare olan hisse boru (|) ile basqa komandaya oturulmur;
#   - isare yonlendirme (> < >>) hedefi deyil;
#   - zerersiz hissede dirnaqsiz movterize "(" yoxdur (PowerShell alt ifadesi).
# Qalan her sey (cat, type, Get-Content, copy, python, node, cmd, deyisen menimsetme ...) bloklanir.

$ErrorActionPreference = 'Stop'
try {
    $giris = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $komanda = [string]$giris.tool_input.command
} catch {
    exit 0
}

$ISARE = @(
    '\.env(?![\w.-])',          # .env (amma .env.example yox)
    '\.en?[*?\[]',              # .e*  .en?  .en[v]  kimi sablonlar
    'texniki[\\/]+\*(?![\w.])'  # texniki/*  (texniki/*.bat yox)
)

function Test-Isare([string]$s) {
    $t = $s -replace '[\"''`^]', ''
    foreach ($n in $ISARE) { if ($t -match $n) { return $true } }
    return $false
}

function Stop-Qadagan([string]$sebeb) {
    [Console]::Error.WriteLine("QADAGAN ($sebeb): texniki/.env faylinda sirler var, onu oxumaq, kocurmek ve deyismek olmaz. Lazimi ayarlar ucun texniki/.env.example faylina baxin.")
    exit 2
}

# 1. Isare yoxdursa - hec ne yoxlamaga ehtiyac yoxdur
if (-not (Test-Isare $komanda)) { exit 0 }

# 2. Isare var + komanda evezlemesi / backtick / proses evezlemesi -> blok
if ($komanda -match '\$\(|`|<\(|>\(|\$\{') { Stop-Qadagan 'evezleme' }

# 3. Yonlendirme hedefi sirr fayli -> blok
foreach ($m in [regex]::Matches($komanda, '[<>]+\s*([^\s;|&]+)')) {
    if (Test-Isare $m.Groups[1].Value) { Stop-Qadagan 'yonlendirme' }
}

# 4. Komandani dirnaqlara hormetle hisselere bolurük: ; & | yeni setir
$hisseler = New-Object System.Collections.ArrayList
$cari = New-Object System.Text.StringBuilder
$dirnaq = [char]0
foreach ($c in $komanda.ToCharArray()) {
    if ($dirnaq -ne [char]0) {
        [void]$cari.Append($c)
        if ($c -eq $dirnaq) { $dirnaq = [char]0 }
        continue
    }
    if ($c -eq '"' -or $c -eq "'") { $dirnaq = $c; [void]$cari.Append($c); continue }
    if ($c -eq ';' -or $c -eq '&' -or $c -eq '|' -or $c -eq "`n" -or $c -eq "`r") {
        [void]$hisseler.Add(@{ metn = $cari.ToString(); ayirici = [string]$c })
        [void]$cari.Clear()
        continue
    }
    [void]$cari.Append($c)
}
[void]$hisseler.Add(@{ metn = $cari.ToString(); ayirici = '' })

$ZERERSIZ = @('echo', 'write-output', 'write-host')
$GIT_OXUYAN = @('show', 'cat-file', 'diff', 'grep', 'blame', 'archive', 'hash-object', 'stash',
                'apply', 'format-patch', 'bundle', 'difftool', 'notes', 'replace', 'filter-branch', 'fast-export')

foreach ($h in $hisseler) {
    $metn = [string]$h.metn
    if (-not (Test-Isare $metn)) { continue }

    # boru ile oturulurse -> blok
    if ($h.ayirici -eq '|') { Stop-Qadagan 'boru' }

    $sozler = @([regex]::Matches($metn, '"[^"]*"|''[^'']*''|\S+') | ForEach-Object { $_.Value })
    if ($sozler.Count -eq 0) { continue }

    # evvelindeki VAR=deyer menimsetmelerini otururuk (arxasinca komanda varsa)
    $i = 0
    while ($i -lt $sozler.Count - 1 -and $sozler[$i] -match '^[A-Za-z_][A-Za-z0-9_]*=') { $i++ }
    $feil = ($sozler[$i] -replace '[\"''`^]', '').ToLower()
    $feil = ($feil -split '[\\/]')[-1] -replace '\.exe$', ''

    $zererisz = $false
    if ($ZERERSIZ -contains $feil) {
        $zererisz = $true
    } elseif ($feil -eq 'git') {
        $alt = $null; $j = $i + 1; $tehlukeli = $false
        while ($j -lt $sozler.Count) {
            $s = $sozler[$j]
            if ($s -eq '-c' -or $s -like '--exec*' -or $s -like '--config*') { $tehlukeli = $true }
            if ($s -eq '-C' -or $s -eq '-c' -or $s -eq '--git-dir' -or $s -eq '--work-tree') { $j += 2; continue }
            if ($s.StartsWith('-')) { $j++; continue }
            $alt = ($s -replace '[\"'']', '').ToLower(); break
        }
        $guc = @($sozler | Where-Object { $_ -eq '-f' -or $_ -eq '--force' }).Count -gt 0
        if (-not $tehlukeli -and $alt -and ($GIT_OXUYAN -notcontains $alt) -and -not ($alt -eq 'add' -and $guc)) {
            $zererisz = $true
        }
    }

    # zererisz komandada dirnaqsiz "(" (PowerShell alt ifadesi) -> zererisz deyil
    if ($zererisz) {
        foreach ($s in $sozler) {
            if (-not ($s.StartsWith('"') -or $s.StartsWith("'")) -and $s.Contains('(')) { $zererisz = $false }
        }
    }

    if (-not $zererisz) { Stop-Qadagan "komanda: $feil" }
}
exit 0
