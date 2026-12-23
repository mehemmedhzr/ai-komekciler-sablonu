# AI Assistants for a Manager (Claude Code template)

A folder-based team of AI assistants for a department head, running in **Claude Code** (Claude desktop app → Code). The manager talks to one **Lead assistant**, which routes each request to a specialist defined in a plain Markdown file. Everything the assistants produce is a **draft**: nothing is ever sent, deleted or changed in a portal.

The template's working language is **Azerbaijani** (file names, rules, outputs). It ships with a fictional organisation, **"Nümunə Qurum"**, so everything runs in test mode out of the box.

## What it does

| Assistant | Command | Does |
| --- | --- | --- |
| Lead assistant | `/brif` | Routes requests; daily morning brief (mail, meetings, tasks) |
| Mail assistant | `/poct` | Sorts mail, flags suspicious messages, writes reply **drafts** |
| Task tracker | `/tapsiriqlar` | Overdue / upcoming / awaiting-review tasks (mail + Redmine) |
| Weekly reporter | `/hesabat` | Merges department reports from mail and an internal portal |
| Sector radar | `/radar` | Top 3 sector news per week; sector and sources are config |
| Document reader | `/sened` | Contract/spec summary: top risks first, then gaps |

## Architecture

```text
Manager ──► Lead assistant (CLAUDE.md + agentler/bas-komekci.md)
              │  routes to agentler/*.md (Status: aktiv)
              ▼
      ┌──────────────┬───────────────┬────────────────┬──────────────┐
      │ Mail         │ Tasks         │ Reports        │ Radar / Docs │
      ▼              ▼               ▼                ▼
 texniki/poct    texniki/redmine  texniki/portal   web search, giris/
 Exchange EWS    Redmine REST     browser + oxu.js
 read + drafts   GET only         read only
      │              │               │
      └──── texniki/brif_melumat.py ─┘──► texniki/ofis_ekrani.py ──► brief, push text,
                                            (all counts, one place,    private claude.ai
                                             consistency test)         "office screen"
```

- **Adapters have no forbidden code**: no send/delete/move in the mail adapter, no non-GET in Redmine, no click/submit/network in the portal script. Tests check the source on every run.
- **Secrets** live in Windows Credential Manager; `texniki/.env` holds only non-secret settings and is blocked for Claude by a deny rule and a PreToolUse hook.
- **Organisation data** lives in `bilik/*.md` (git-ignored); the repo only has `*.example.md`.
- **Name matching** (`texniki/adlar.py`): the same person written in any order or transliteration (ə→e/a, ş→sh, x→kh…, patronymic ignored) is matched against a people registry (`bilik/insanlar.md`) by mail → Redmine id → known variants → name. Ambiguous or unknown names are reported as unrecognised, never as "no report". In test mode a separate fictional registry (`texniki/test-data/insanlar-test.md`) is used; the two registries are never mixed.
- **Large Redmine instances**: all pages are read (even if the server shrinks the page size), a safety cap marks incomplete lists (`kesildi`) and the brief shows "list incomplete"; outputs stay compact (counts + short lists), tasks overdue by more than 30 days collapse into one line. `test_redmine_hecm.py` checks this against a fake Redmine with 8000 fictional tasks.

## Quick start

1. Install Python 3.13 (64-bit), Git and the Claude desktop app (see `texniki/paketler/SIYAHI.md` for official URLs and hash checks).
2. Clone and open the folder in Claude → Code.
3. Run `texniki\qurasdir-paketler.bat` (only needed for real Exchange).
4. In Claude, type `/qurulum` — copies the example knowledge files, runs the tests, creates the private office screen and scheduled tasks.
5. Try `/brif`, `/poct`, `/radar` — all in test mode with Nümunə Qurum data.
6. Connect real systems: copy `texniki/.env.example` to `texniki/.env`, set `POCT_REJIMI=ews` / `REDMINE_REJIMI=api`, store secrets with `texniki\sifreni-yaz.bat` / `texniki\acari-yaz.bat`.

Tests:

```text
python texniki/poct/test_poct.py
python texniki/redmine/test_redmine.py
python texniki/redmine/test_redmine_hecm.py
python texniki/portal/test_portal.py
python texniki/test_ofis.py
python texniki/test_adlar.py
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/test-env-qoruma.ps1
```

## Documents

- `QURASDIRMA.md` — step-by-step setup for a non-technical user (Azerbaijani)
- `OXU-MENI.md` — how to use, change, add and disable assistants
- `TEHVIL-SABLONU.md` — checklist for setting it up for someone else
- `SECURITY.md` — no-send policy, prompt-injection handling, secrets
- `texniki/README.md` — technical notes

## License

MIT — see `LICENSE`.
