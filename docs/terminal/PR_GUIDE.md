# Terminal PR Guide — Phase 3 & Phase 4

> Fork URL placeholder: замените `YOUR_GITHUB_USER` на ваш GitHub username.

---

## 1. One-time setup

### 1.1 Fork on GitHub

1. Open https://github.com/microsoft/RD-Agent
2. Click **Fork** → create fork under your account

### 1.2 Add fork remote

```powershell
cd c:\Users\QWERTY\Desktop\RD-Agent\RD-Agent

git remote add myfork https://github.com/YOUR_GITHUB_USER/RD-Agent.git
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
**Head:** `YOUR_GITHUB_USER/RD-Agent` → `feat/terminal-phase3-execution`

### Via GitHub web UI

https://github.com/microsoft/RD-Agent/compare/main...YOUR_GITHUB_USER:RD-Agent:feat/terminal-phase3-execution

### Via gh CLI

```powershell
gh pr create --repo microsoft/RD-Agent `
  --base main `
  --head YOUR_GITHUB_USER:feat/terminal-phase3-execution `
  --title "feat(terminal): Phase 2 closure and Phase 3 execution desk" `
  --body-file docs/terminal/PR_BODY_PHASE3.md
```

---

## 4. Create PR — Phase 4

**Recommended:** open after Phase 3 is merged, base = `main`.

**Alternative (stacked review):** base = `feat/terminal-phase3-execution` until Phase 3 merges, then retarget to `main`.

### Via GitHub web UI

https://github.com/microsoft/RD-Agent/compare/main...YOUR_GITHUB_USER:RD-Agent:feat/terminal-phase4-tiger

### Via gh CLI

```powershell
gh pr create --repo microsoft/RD-Agent `
  --base main `
  --head YOUR_GITHUB_USER:feat/terminal-phase4-tiger `
  --title "feat(terminal): Phase 4 Tiger adapter and multi-broker UI" `
  --body-file docs/terminal/PR_BODY_PHASE4.md
```

---

## 5. Branch map

| Branch | HEAD commit | Scope |
|--------|-------------|-------|
| `feat/terminal-phase3-execution` | `4a14987f` | Phase 2 closure + Phase 3 execution |
| `feat/terminal-phase4-tiger` | `0a2c6eb0` | Phase 4 Tiger + multi-broker (includes Phase 3) |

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
