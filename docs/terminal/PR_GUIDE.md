# Terminal PR Guide — Phase 3 & Phase 4

> Fork: https://github.com/qwertyregion/RD-Agent — создайте fork на GitHub, если репозиторий ещё не существует.

---

## 1. One-time setup

### 1.1 Fork on GitHub

1. Open https://github.com/microsoft/RD-Agent
2. Click **Fork** → create fork under your account

### 1.2 Add fork remote

Remote `myfork` уже добавлен:

```
myfork → https://github.com/qwertyregion/RD-Agent.git
```

Если нужно пересоздать:

```powershell
cd c:\Users\QWERTY\Desktop\RD-Agent\RD-Agent

git remote remove myfork
git remote add myfork https://github.com/qwertyregion/RD-Agent.git
git remote -v
```

### 1.3 Install GitHub CLI (optional, for `gh pr create`)

```powershell
winget install GitHub.cli
gh auth login
```

---

## 2. Push branches

### Phase 3

```powershell
git checkout feat/terminal-phase3-execution
git push -u myfork feat/terminal-phase3-execution
```

### Phase 4 (after Phase 3 push, or in parallel)

```powershell
git checkout feat/terminal-phase4-tiger
git push -u myfork feat/terminal-phase4-tiger
```

---

## 3. Create PR — Phase 3

**Base:** `microsoft/RD-Agent` → `main`  
**Head:** `qwertyregion/RD-Agent` → `feat/terminal-phase3-execution`

### Via GitHub web UI

https://github.com/microsoft/RD-Agent/compare/main...qwertyregion:RD-Agent:feat/terminal-phase3-execution

### Via gh CLI

```powershell
gh pr create --repo microsoft/RD-Agent `
  --base main `
  --head qwertyregion:feat/terminal-phase3-execution `
  --title "feat(terminal): Phase 2 closure and Phase 3 execution desk" `
  --body-file docs/terminal/PR_BODY_PHASE3.md
```

---

## 4. Create PR — Phase 4

**Recommended:** open after Phase 3 is merged, base = `main`.

**Alternative (stacked review):** base = `feat/terminal-phase3-execution` until Phase 3 merges, then retarget to `main`.

### Via GitHub web UI

https://github.com/microsoft/RD-Agent/compare/main...qwertyregion:RD-Agent:feat/terminal-phase4-tiger

### Via gh CLI

```powershell
gh pr create --repo microsoft/RD-Agent `
  --base main `
  --head qwertyregion:feat/terminal-phase4-tiger `
  --title "feat(terminal): Phase 4 Tiger adapter and multi-broker UI" `
  --body-file docs/terminal/PR_BODY_PHASE4.md
```

---

## 5. Branch map

| Branch | HEAD commit | Scope |
|--------|-------------|-------|
| `feat/terminal-phase3-execution` | `4a14987f` | Phase 2 closure + Phase 3 execution |
| `feat/terminal-phase4-tiger` | `b22e4c4e` | Phase 4 Tiger + multi-broker + PR docs |

Phase 4 branch is **ahead** of Phase 3 by 1 commit. If Phase 3 merges first, rebase Phase 4:

```powershell
git checkout feat/terminal-phase4-tiger
git fetch origin
git rebase origin/main
git push -f myfork feat/terminal-phase4-tiger
```

---

## 6. Verify before PR

```powershell
cd gateway; python -m pytest tests -q
cd ../terminal; npm run build
```

Expected: **29/29** gateway tests, terminal build OK.
