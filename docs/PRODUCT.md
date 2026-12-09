# Nightshift

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users and purpose

Developers who want coding agents to make useful progress across selected repos
while they sleep, then review and merge changes in the morning. Explicit inputs,
isolated branches, real checks and readable results matter more than volume.

## Stack

Proposed: Python 3.11+ stdlib local runner and static HTML/CSS/JavaScript website.
The user's stack question is pending. This is an implementation assumption.

## Capabilities and constraints

Requested: repo exploration, project ideas, bug fixes, draft PRs, learning from
previous work, Obsidian-compatible notes, repo graph, deadline and stop controls.
Initial implementation is in progress; README records what actually works.
No automatic merges or account rotation. No automatic remaining-quota claim.
Worktrees isolate changes, not agent permissions. The local machine must stay on.
The public website cannot launch work on visitors' computers.

## Brand and evidence

Working name Nightshift, pending user answer. Simple technical language and a
distinctive web experience. No supplied customers, benchmarks or testimonials.
Public examples must be labeled. Existing Nightshift skill informs the queue,
budget, checks, morning review and lessons. Hermes is a reference, not a partner.

## Principles

- Select repos explicitly; never scan home by default.
- Leave every change reviewable and never merge automatically.
- Link lessons to observed outcomes.
- Keep knowledge as portable files owned by the user.

This file uses docs/ because the repository's Markdown hook forbids new root
PRODUCT.md files. That hook-provided path takes precedence over the skill default.
