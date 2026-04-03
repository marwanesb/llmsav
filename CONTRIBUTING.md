# Contributing Guide — LLM-Agent-SAV

## 👥 Team Branch Map

| Branch   | Owner    | 
|----------|----------|
| `agent1` | Jaouad   |
| `agent2` | Oumaima  |
| `agent3` | Aya      |
| `agent4` | Ali      |
| `agent5` | Oussama  |
| `agent6` | Haitam   |
| `agent7` | Marwane  |

---

## 🌿 Branch Strategy

```
main           ← Demo-ready code only. Never push here directly.
  └── develop  ← Integration branch. Never push here directly.
        ├── agent1
        ├── agent2
        ├── agent3
        ├── agent4
        ├── agent5
        ├── agent6
        └── agent7
```

---

## ⚙️ Daily Workflow — Do This EVERY Morning Before Coding

```bash
# 1. Go to develop and get the latest changes
git checkout develop
git pull origin develop

# 2. Go to your branch
git checkout agentX   # replace X with your number

# 3. Sync your branch with latest develop
git merge develop

# 4. Start coding
```

> ⚠️ If you skip this step daily, you WILL have conflicts.

---

## 📤 How To Submit Your Work (Pull Request)

```
1. Finish your work on your branch
2. Test it locally — make sure it runs
3. Go to GitHub → open a Pull Request → base: develop
4. Write a clear title (see commit format below)
5. Assign 1 teammate as reviewer
6. Wait for approval before merging
7. Move your Jira ticket to Done
```
<!-- PR = Pull Request -->
> ❌ Never merge your own PR without at least 1 approval.
> ❌ Never push directly to develop or main.

---

## ✅ Definition of Done

A task is DONE only when ALL of these are true:

- [ ] Code written and works locally
- [ ] Every line of code is understood (no blind AI copy-paste)
- [ ] Pull Request opened to `develop`
- [ ] At least 1 teammate reviewed and approved
- [ ] Jira ticket moved to **Done**
- [ ] Teammates who depend on your work are informed

---

## 💬 Commit Message Format

```
feat: add email parser logic
fix: resolve VIN validation bug
chore: update dependencies
docs: update README
refactor: clean orchestrator flow
test: add unit test for RAG search
```

> Keep messages short and clear. No "fix", "update", "done" alone.

---

## 🤝 Team Rules

1. **Work only on your branch** — never touch someone else's branch without their agreement
2. **Sync with develop every morning** — no exceptions
3. **Small frequent PRs** — don't wait until everything is done to merge
4. **AI code is allowed** — but you must understand every line before pushing
5. **If you are blocked** — say it immediately in the group chat, don't stay silent
6. **No one is done until it's integrated** — pushing is not done, merging is not done, working in the full system = done

---

## 📅 Team Rhythm

| When | What |
|------|------|
| Every morning | Post standup in group chat: ✅ Done / 🔨 Today / 🚧 Blocked |
| Tuesday | 15 min sync call — are we on track? |
| Thursday | 20 min retro — what went well, what didn't, what to fix |

---

## 🚨 If You Have a Conflict

```bash
# 1. Pull latest develop
git checkout develop
git pull origin develop

# 2. Go back to your branch
git checkout agentX

# 3. Merge develop into your branch
git merge develop

# 4. Resolve conflicts in VS Code
# 5. After resolving:
git add .
git commit -m "fix: resolve merge conflict with develop"
git push origin agentX
```

> If you can't resolve it — call Ali before pushing anything broken.