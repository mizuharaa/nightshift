# Nightshift

You sleep. Your agent works through the queue. You review the branches in the morning.

[Explore the website](https://nightshift-agent.true-fig-0828.chatgpt.site)
or [plan your first shift](#plan-tonight).

Nightshift is a local runner for coding agents you already use. Pick the repos,
set a check and a stopping point, then let it work on one small task at a time.
It can find TODOs and unfinished handoffs, keep a map of related projects, and
turn checked changes into draft pull requests. It never merges them.

**Early preview, not a hosted agent service.** The runner works now; provider login,
permissions and repo setup stay on your machine. Tests use fake agents in real
temporary Git repos. Live Codex/Claude sessions and GitHub PR creation have not
been verified in this release.

## What it does

- Scans only repos you list. Finds tracked TODOs, FIXMEs and open handoff items.
- Keeps proposed tasks separate from approved work. `--discover` lets you opt in
  once per run to executing scanned tasks in repos with configured checks.
- Gives each attempt its own branch and Git worktree. Your main checkout stays put.
- Runs the check before and after the agent, records both results, and commits
  only changes whose after-check passes. A failing baseline is allowed for bug fixes.
- Stops at your deadline, task cap, stop request, command timeout or agent limit.
- Creates draft GitHub PRs only with `--publish`. Otherwise every branch stays local.
- Writes a morning review with check exits, diff size, branch, commit and review steps.
- Exports a repo/task/dependency/lesson graph and linked Markdown notes for Obsidian.
- Uses human feedback and observed merges as lessons for later tasks. It does not
  rewrite its permissions or invent lessons from an unreviewed result.

## Start locally

Requires Python 3.11+, Git, and a configured coding-agent CLI. No runtime Python
dependencies. GitHub CLI is optional, needed only to publish draft PRs.

```sh
git clone https://github.com/mizuharaa/nightshift.git
cd nightshift
python -m nightshift init
```

Edit `nightshift.local.json`. Start with one repo you trust:

```json
{
  "repos": [
    {
      "name": "my-app",
      "path": "../my-app",
      "base": "main",
      "check": ["python", "-m", "unittest", "discover", "-s", "tests"]
    }
  ],
  "agent": ["codex", "exec", "--sandbox", "workspace-write", "{prompt}"],
  "max_tasks": 3,
  "timeout_seconds": 900
}
```

Paths are relative to the config file. List the repository root, not its parent.
Set `check` to the repo's real test/build command. Arguments are a JSON array,
not a shell string: use `["npm", "test"]`, not `"npm test"`. On Windows use an
actual executable or a wrapper you control; see the platform notes below.

```sh
python -m nightshift scan
python -m nightshift queue
python -m nightshift approve TASK_ID
python -m nightshift run --until 07:00
python -m nightshift report
```

Prefer an installed command? `python -m pip install -e .` adds `nightshift`, which
accepts the same arguments. This repository does not claim a published PyPI release.

## Go until morning

```sh
python -m nightshift run --discover --watch --until 07:00 --max-tasks 6
```

`--discover` is permission to execute TODO/handoff candidates in your allowlisted
repos when each repo has a check configured. It does not approve manually added
ideas, repos without checks, or new repositories. Read the repository and its
instructions before granting it this permission. Repeated scans do not rerun
completed tasks with the same repository, source file and goal.

`--watch` waits for more approved work when the queue is empty. With discovery it
rescans every five seconds. Without a deadline it can keep waiting until you stop
it. The task cap still wins. An `HH:MM` time means the next occurrence in your
machine's local timezone; an ISO timestamp must include its timezone.

From another terminal, in the same directory:

```sh
python -m nightshift stop
python -m nightshift resume
python -m nightshift run --until 07:00
```

Stop requests interrupt the active command and end the run; partial work remains
in its worktree. `resume` clears the stop flag only when no runner is active.
It does not launch anything. Approved tasks continue on the next run. After a
crash, interrupted work requires review and an explicit `retry TASK_ID`, which
creates a new worktree and leaves the old one alone.

There is no hidden account-quota meter. Caps count attempts, not tokens or money.
Output indicating a usage/rate limit stops the run. Nightshift does not switch
accounts or providers to evade a limit. The default is three attempts, each
command limited to fifteen minutes. Set a smaller cap when usage is tight.

## Add an idea and publish a draft

`python -m nightshift propose` prints a versioned JSON document without writing
state, queueing work, invoking an agent or running checks. It reads the latest 20
commits on each configured base branch for explicit TODO/FIXME follow-ups and
local Markdown links or `[[wiki links]]` to tracked notes. Links are repo-relative;
wiki links may omit `.md`. Notes use their current working-copy contents and may
also contain open handoff sections. Evidence identifies the linking commit and
message line or current note path and line. Review it: old follow-ups may be stale.

The version 1 output is `{"version": 1, "proposals": [...]}`. Each proposal has
`id`, `repo`, `title`, `goal`, `evidence` (strings), `kind: "idea"`,
`status: "proposed"`, and `check` (an argv array, empty when not configured).
The output is validated before printing. No results means an empty array.
Only one link hop and 20 notes are considered per repo, within the existing
1,500 tracked-path, 128 KB text and 50-candidate bounds. External, untracked,
escaping and sensitive note paths are skipped. This is explicit evidence
extraction, not model-generated bug detection or recursive vault discovery.

Review the JSON, then use `add` and `approve` below for a chosen goal. `propose`
does not feed `run --discover`; existing TODO/handoff scanning remains separate.

```sh
python -m nightshift add my-app "Handle empty search" --goal "Return an empty list when the search input is blank; preserve existing search behavior."
python -m nightshift approve TASK_ID
python -m nightshift run --max-tasks 1 --publish
```

Publishing uses your existing Git and `gh` authentication. It pushes a new
`nightshift/…` branch to the configured remote (`origin` by default), then opens
a **draft** PR against the configured base. It never merges, force-pushes, deletes
branches or removes worktrees. If PR creation fails after pushing, the report
says the branch is already on the remote. Review that branch before retrying.

## Keep a project memory

```sh
python -m nightshift export --vault ../my-project-notes
python -m nightshift feedback TASK_ID --lesson "Run the serializer test before the whole suite" --evidence "Reviewed PR 12: the focused test reproduced the bug"
python -m nightshift learn
```

Open the chosen folder as an Obsidian vault, then open Graph view. The export
writes only its own `Nightshift/` subfolder and refuses an existing, unowned
folder. Nodes link repos, tasks, shared dependencies and lessons with `[[links]]`.
There is no Obsidian plugin or account required. `export` without `--vault` writes
only `.nightshift/graph.json`. Exported labels can include private project details;
keep the vault private unless you have reviewed it.

`learn` records a completed commit only after it is an ancestor of the configured
base branch. It runs before new work too. Human feedback needs an evidence note;
the latest thirty lessons enter prompts as advisory context. This is durable
project memory, not model training or permission to change the rules.

## Agent and platform notes

The Codex template uses documented noninteractive mode and `workspace-write`.
For Claude, initialize with `python -m nightshift init --agent claude`; the template
is `["claude", "-p", "{prompt}"]` and retains its configured permissions. Configure
your provider interactively first. Approval-required operations may be denied
instead of completing unattended. No template disables safety checks or grants
unrestricted access. See [Codex noninteractive mode](https://developers.openai.com/codex/noninteractive)
and [Claude CLI reference](https://code.claude.com/docs/en/cli-reference).

On Windows, Python launches commands without visible console windows. Some tools
install only `.cmd`/`.ps1` shims; those are not portable direct executables. Use a
trusted executable path, or an explicit interpreter argv for your own wrapper.
On POSIX, commands run in a separate process group. Stop/timeout termination is
best effort for descendants; tools that detach themselves can outlive their parent.

## Files and boundaries

Private local files are ignored: `nightshift.local.json` and `.nightshift/`.
The latter holds SQLite state, worktrees, command logs, prompts, `REVIEW.md`,
`report.json` and historical reports. Keep it on a local disk, not a shared drive.
Do not publish it. Logs may contain output from your own repo or agent.

Worktrees isolate changes, **not security permissions**. Checks and agent commands
are executable code you explicitly trust. Provider sandboxing remains separate.
The credential/path check before commit is a precaution, not a security scanner.
It inspects common sensitive filenames and token patterns in changed files below
1 MB; it cannot prove that a diff contains no secrets. Direct file arguments in
the configured check are fingerprinted: if the agent changes an entrypoint,
the task stops for review. This does not detect every way to weaken a test suite,
change an imported helper or alter a package script. Passing checks are never proof
that the agent preserved their intent. New tests are allowed; inspect the full diff.
Runner-owned Git commands disable repository hooks so unrelated hooks do not run
unattended; your explicitly configured check still runs trusted project code.
No automatic dependency installation, remote fetching,
production deployment or self-modification is performed by the runner.

Scanning is deliberately bounded to 1,500 tracked paths and 50 candidates per
repo, with text files at most 128 KB. This preview extracts explicit TODO/handoff
evidence and shared package dependencies; it does not understand every codebase
or automatically discover every bug. Add your own ideas when no evidence exists.
Build outputs should be git-ignored: a baseline check that dirties the worktree
blocks the task so generated files cannot be mistaken for agent edits.

## Verify and contribute

```sh
python -m unittest discover -s tests -v
python -m compileall -q nightshift
```

Tests create temporary repos and use local fake-agent commands. They cover dirty
main checkout preservation, checks, caps, deadline/stop/timeout handling, locks,
discovery, retries, graph/vault exports, lessons and draft-PR command construction.
They send no paid model request or live GitHub mutation. CI includes Windows and
Linux on Python 3.11/3.13; a configured CI matrix is not a claim those jobs ran.

Keep changes focused and include a failing-before/passing-after check. For a new
provider, add an argv template and documented permission behavior before adding
integration complexity. MIT licensed.
## Morning brief

Run `python -m nightshift morning` after configuring repositories. It reads local base branches, summarizes the last run and writes private `.nightshift/morning.json`. Open that file in the website's morning preview or use the printed IDs. For private repos you can open `site/index.html` offline.

Write optional owner instructions in `.nightshift/briefs/REPO_NAME.md` (UTF-8, up to 4,000 characters). Keep credentials out. Example:

```md
# Target
Keyboard access in the search dialog. Leave billing alone.
- [ ] Return focus to the trigger when the dialog closes
- [ ] Add a keyboard regression test
```

Unchecked bullets come first, followed by explicit commit follow-ups when there is no open checklist, then a review of the latest commit. Run `python -m nightshift pick ID` to propose a current choice. It snapshots the instructions for that task's agent prompt. Changes to the brief or base invalidate old picks. Approval and execution remain separate. Instructions guide the model and cannot grant additional permissions.


## Plan tonight

![Tonight preview with sample tasks and limits](docs/tonight.png)

[Phone layout](docs/phone.png) · [Morning brief](docs/morning.png)

Nightshift runs in a terminal on a machine you keep awake. Its website is an editor for local files. It never launches your runner. Use the checkout or install it into your Python environment with `python -m pip install -e .`. Start in a folder with your trusted config. Run `python -m nightshift init --agent codex` once if needed. Claude Code and OpenCode presets use `--agent claude` and `--agent opencode`. For another noninteractive agent, set the config's agent array to the executable and arguments with a literal `{prompt}` placeholder. Test one disposable task and check sandbox permissions before overnight use. On Windows use a native executable instead of a shell wrapper.

Add targets to `.nightshift/briefs/REPO.md` using the exact repo name from your config. Put estimates on individual lines.

```md
# Search accessibility
Keep the dialog layout. Only change keyboard behavior.
- [ ] [fix:small] Restore focus after closing search
- [ ] [test:medium] Cover keyboard navigation across results
```

1. Run `python -m nightshift plan` to list work and refresh `.nightshift/tonight.json`. Optionally filter with `--repo atlas --goal focus --kind fix --size small`. Kind accepts feature, fix, test, docs, chore or other. Size accepts small, medium, large or unrated. Untagged work is other/unrated. Estimates filter the list. They do not enforce hours, token use or lines changed.
2. Open the file in Tonight. Select in execution order, choose a stop time and save shift.json. Filtering leaves earlier selections intact. Each checked item is one slice and uses one task slot. The saved count cannot exceed max_tasks. Stop time is the next occurrence of the selected local HH:MM.
3. For each new suggestion run `python -m nightshift pick ID`. Inspect the proposal, instructions and check. Explicitly approve each wanted proposal with `python -m nightshift approve ID`. Already approved work needs no repeat approval. If a file changed, refresh before picking.
4. Run `python -m nightshift run --plan PATH_TO_SHIFT_JSON` to execute only those approved IDs. Keep the same --config and --state before each subcommand. Omit --publish for local work. With --publish the draft PR budget counts attempts, including failed ones. A zero budget keeps every branch local.
5. Run `python -m nightshift morning` and open morning.json in Morning brief. Expand a branch under Last run to inspect changed paths and the commit. REVIEW.md also records paths and check results. No merge happens automatically.

### CLI and editor shortcuts

Copy [the portable skill](skills/nightshift/SKILL.md) to the relevant location below, preserving an existing local skill if customized. Reload the client after installation.

| Client | Entry point |
| --- | --- |
| Claude Code | ~/.claude/skills/nightshift/SKILL.md then /nightshift |
| Codex CLI or IDE | ~/.agents/skills/nightshift/SKILL.md then $nightshift |
| OpenCode | .opencode/skills/nightshift/SKILL.md in your workspace, then ask to use nightshift |
| VS Code and compatible task runners | Merge [the process tasks](examples/vscode-tasks.json) into .vscode/tasks.json and run Nightshift: plan tonight |
| Other IDE terminals | Run python -m nightshift plan |

Use the host client's own permissions for any agent process. Installing a skill does not grant unattended access or activate a scheduler.

### Ask Meta Muse for a second opinion

Run `python -m nightshift plan --muse` or `python -m nightshift morning --muse`. Inspect the generated `.nightshift/muse-plan.json` or `.nightshift/muse-morning.json` before sharing it with your Muse. The first uses the same repo, goal, kind and size filters as the planner. The second summarizes last-run outcomes and the next suggestion per repo. Repo names, task IDs, goals and outcome titles can contain private information. The exporter excludes check commands, full briefs, logs and changed paths.

The export stays local until you choose to share it. Review suggested IDs against a fresh plan before picking any. A Muse reply cannot approve a task or start a shift.
