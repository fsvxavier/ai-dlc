# Adding a Repo to the Work

> **Audience**: the architect, developer and product personas, and any persona that finds mid-work that the change needs
> another repo.

An intent covers the code of the repos it started with. When the change needs another repo, that repo joins the work
through the person, at any stage. This skill has no command that clones or registers a repo: the person does that, and
the agent records the decision.

---

## 1. When a repo joins

- **The change will modify it** (a contract changes there, a migration runs there, Code Generation writes there): it
  joins the work.
- **You only read it** (to learn an API, a schema or a convention): it does not join. Read it where it is, and use
  `aidlc/spaces/<space>/codekb/<repo>/` if the repo has been reverse-engineered.

## 2. How it joins

1. Stop before you change anything in the new repo. Say which repo, and why the change needs it.
2. Ask the person, as a question with `[Answer]:` options: clone it beside the project, point to a folder that already
   has it, or leave it out of this work and change the plan instead. Give the person the clone command as a suggestion,
   for example `git clone -- <address> "<workspace>/<name>"`. Never clone a repo the person has not named or approved.
3. Once the folder is there, record the decision:

   ```
   python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<current-slug> question_kind=repo-join decision=<name>
   ```

   Add a `reason='<why the change needs it>'` field, using the person's words when they gave them.
4. Say once what happened and how to undo it: remove the repo from the work's stage artifacts and record the
   reversal the same way.

The repo name is the folder's name beside the project. Use the same name in the stage artifacts and in the code
knowledge base path.

## 3. After Units are approved

Adding a repo does not change the approved Units by itself. Ask the person whether the approved Units still stand. If they
do not, return to Units Generation as `references/protocol/changes.md` describes.

A Unit that changes the new repo names it in its Code Generation plan. Reverse Engineering shows as behind for the new
repo until someone revisits it.

## 4. When the repo cannot be reached

- **The clone failed**: report the reason the person gives or the git error, and ask how they want to proceed. Record
  nothing for a repo that is not in the folder.
- **No clone address**: ask the person for it. Do not guess one from a search result.
- **The repo is private and the agent has no access**: the person clones it. The agent does not ask for credentials.

## 5. A team's own rule

A team that wants to be asked before any repo joins writes one line under `## Mandated` in
`aidlc/spaces/<space>/memory/team.md`, and reads it at stage entry with the rest of the layered rules
(`rules-reading.md`). Where the team says where to look a repo up, the same file holds that practice under the
matching heading.
