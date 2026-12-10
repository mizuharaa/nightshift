# Nightshift: website and optional desktop companion

Status: proposed for review, before frontend or backend implementation.
Visual authority: the user's eleven AgentMail and Graphical screenshots supplied
on December 9, 2026. These replace the prior night-dispatch visual direction for
this proposed redesign. Existing shipped design documents remain unchanged until
the new direction is accepted and built.

## Product promise

“Clock out. Wake up to work worth reviewing.”

For developers who already use coding agents: choose repos and work, set a stopping
time, then review checked branches in the morning. The website should make this
workflow understandable through a working example before asking anyone to install.
The desktop companion makes the same local runner easier to operate. The CLI and
skill remain usable independently.

## Existing architecture, in ten lines

1. The public website is static HTML, CSS and JavaScript in `site/`.
2. Its demo, graph and example review are browser-only interactions.
3. The local engine is a Python package with no runtime dependencies.
4. `cli.py` exposes configuration, discovery, queue, execution and review commands.
5. `project.py` validates configured repos and scans bounded source material.
6. `store.py` persists tasks and outcomes in SQLite and owns the runner lock.
7. `runner.py` creates worktrees, invokes agents, runs checks and enforces stops.
8. Publishing is optional and creates draft PRs for human review.
9. Reports and graph data are files; Obsidian export creates linked Markdown notes.
10. Tests exercise temporary Git repos with fake agents; live-provider proof is pending.

## Website: closely follow the supplied compositions

| Sequence | Reference | Nightshift treatment |
| --- | --- | --- |
| Opening | Graphical 7, 8, 9 | White canvas, compact wordmark/navigation, large centered statement and colorful inline tool objects. A broad interactive desktop preview dominates the first screen. |
| Try a night | Graphical 8, 9 | A large rounded app frame. Select an example repo and agent, set an end time, then play a clearly labeled sample run. The same frame transitions from Tonight to Running to Morning. |
| What happens overnight | AgentMail 1, 2 | Charcoal section with a numbered folder rail and layered content panel. Three working tabs: Find work, Make a branch, Leave a review. Each includes a large visual scene of the actual workflow. |
| Familiar tools | AgentMail 4, 6 | Connected paired panels show Codex/Claude doing work, GitHub holding draft PRs, and Obsidian holding linked notes. Short captions explain each tool's role. |
| Morning handoff | AgentMail 3 | Staggered visual panels show a checked change, a blocked task and an unapproved idea. Use labeled sample outcomes rather than fabricated usage statistics. |
| Install | Graphical 10; AgentMail 5 | Spacious heading and one large terminal panel with copyable, real CLI setup steps. Keep desktop preview visibly separate until an installable release exists. |
| Details and close | Graphical 11 | Restrained feature rows, concise FAQ, then an arc of real product previews and a GitHub call to action. |

Use the references' alignment, generous margins, typography scale, overlapping
objects and large demo surfaces closely. Use Nightshift content and original
product artwork, with no borrowed customer claims or testimonials. White and
neutral gray lead; charcoal anchors the feature section; blue and orange mark
selected tools, folders and events. Replace the current olive/chartreuse palette.
Use a clean sans serif with monospace only for commands and small technical labels.

Background motion follows repo-to-task connections: slow traveling dots and line
movement behind content, quiet object motion in the demo, and short folder/tab
transitions. Keep text still. Provide a visible pause control, honor reduced motion,
and pause hidden/offscreen animation. Mobile stacks the demo and turns the folder
rail into labeled horizontal controls; no essential content depends on hover.

## Desktop add-on: three views

| View | Main job | Contents |
| --- | --- | --- |
| Tonight | Choose what may run | Explicit repo picker, proposed/approved task queue, agent choice, end time, task cap, configured checks and Start. |
| Running | Understand and stop the work | Current task and branch, check state, readable activity, remaining queue, end time and an always-visible Stop. |
| Morning | Decide what to keep | Ready/blocked/interrupted groups, check results, change summary, branch or draft PR links, retry and evidence-backed feedback. |

Use the Graphical demo's restrained light surfaces, compact controls and ample
spacing. A small navigation rail and one main working area are enough. Keep the
repo graph and Obsidian export in a secondary panel. Avoid an embedded general
chat client, editor, plugin marketplace or extra account system.

Suggested extras, after the first complete run: tray status and stop, a morning
notification, opening a branch in the user's editor, and opening exported notes.
Later discovery could propose ideas from Git history with evidence; it must not
silently turn those ideas into approved work. Multiple agents at once are a later
decision: the existing engine runs one task at a time.

## Two build lanes, after this brief is reviewed

Frontend: first deliver a clickable HTML website and the three desktop screens
for visual review. Then implement the optional Electron shell using those screens.
Reuse the existing graph/report presentation where it fits the new layout. The
website remains independently deployable and does not control the local machine.

Backend: keep Python as the only execution engine. Add only the structured status,
queue and configuration operations the desktop screens need. The Electron main
process owns validated local commands; the renderer receives narrow operations,
not arbitrary shell access. Reuse the runner lock, stop behavior, worktrees,
reports and exports. Never let the desktop and CLI create competing runners.

Keep both lanes in the existing public MIT repository:
https://github.com/mizuharaa/nightshift. Small commits separate visual work,
desktop wiring and engine changes. A frontend sample-data adapter allows both
lanes to progress without presenting sample outcomes as real work.

## States and acceptance

Handle first launch, missing agent/Python/Git, invalid repo/check, empty queue,
already-running engine, active work, usage limit, failed check, stop, interrupted
run, failed PR publication and completed morning report. Preserve partial work and
show the recovery action. Longer repo/task names and larger queues must stay usable.
Display the local timezone beside the stopping time.

Check desktop and narrow web layouts, keyboard navigation, focus, contrast, reduced
motion, demo interactions and copy controls. Verify desktop start/status/stop and
report recovery against a temporary repo, then perform a separately authorized
live-provider run before claiming end-to-end provider support.

Proposed first desktop target: Windows, matching the current workspace. A packaged
Python runtime and signed desktop distribution require separate packaging work;
do not advertise a one-click installer before those artifacts exist. Running until
morning requires the computer to stay awake. Task caps are not a token or money
budget, and the app must not invent remaining provider allowance.

## Review decision

Confirm the white demo-led website with dark folder feature sections, plus the
Windows-first three-view desktop companion. This brief does not authorize or claim
completed Electron code, a new design deployment or a running overnight session.

## Visual review screen and reference evidence

The brief now has an HTML review artifact in `design/visual-brief.html`. The
Impeccable decision board presents two compositions of the same pinned references:
the working preview first, or the dark folder workflow first. Expand either card
to inspect the complete page and try its controls. These remain unapproved concept
screens; they do not replace the deployed website or connect to the local runner.

The source page includes the review protocol, source links and frontend/backend
boundaries. `design/check-brief.cjs` creates self-contained versions under the
ignored `.impeccable/mocks/decision/` directory and checks both compositions at
390px and 1440px. Run it with an installed Playwright module; set
`PLAYWRIGHT_MODULE` to its path when it is outside this checkout. No new package
was added for this prototype.

Mobbin MCP was used on December 9, 2026. Retrieved previews were inspected:

- [Graphical installation section](https://mobbin.com/sites/sections/1ac17256-7c1f-48f2-a732-7c9a6a5ba395): white space, centered heading and a large terminal installation panel.
- [AgentMail feature section](https://mobbin.com/sites/sections/16e1199d-34c4-4df9-8e95-f4c86290ce7d): charcoal surface, broad product scene and compact supporting descriptions.
- [AgentMail opening](https://mobbin.com/sites/sections/efe8b8a4-f40f-42bf-a2e5-31a6b50d22b6): prominent orange object against dark connection graphics.

The search did not retrieve the exact Graphical hero or AgentMail folder panel in
the inspected results. The user's supplied screenshots remain the authority for
those compositions. Static reference images do not prove their motion behavior.

The anti-template review protocol is explicit: compare against the actual
references; show useful product scenes rather than decorative metrics; label
sample outcomes; preserve readable type and spacing; verify keyboard focus,
contrast, narrow layouts, motion pause and reduced motion; obtain a fresh visual
review of the rendered artifact. The automatic detector checks only a subset of
this and is not a design-quality certification.
