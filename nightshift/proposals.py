"""Offline, evidence-backed suggestions. Nothing here queues or executes work."""

from pathlib import Path
import re
from urllib.parse import unquote

from .project import NAME, command, followups, git, safe_text, task_id


def validate_proposals(data):
    """Validate the version 1 JSON contract without a schema dependency."""
    if (not isinstance(data, dict) or set(data) != {"version", "proposals"}
            or type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["proposals"], list)):
        raise ValueError("Expected version 1 proposals document.")
    seen = set()
    fields = {"id", "repo", "title", "goal", "evidence", "kind", "status", "check"}
    for item in data["proposals"]:
        if not isinstance(item, dict) or set(item) != fields:
            raise ValueError("Invalid proposal fields.")
        if any(not isinstance(item[key], str) or not item[key].strip() or "\0" in item[key]
               for key in fields - {"check"}):
            raise ValueError("Proposal text must be nonempty strings without NULs.")
        if (not NAME.fullmatch(item["repo"]) or item["kind"] != "idea"
                or item["status"] != "proposed" or len(item["title"]) > 100
                or len(item["goal"]) > 240
                or item["id"] != task_id(item["repo"], item["goal"], item["evidence"])
                or item["id"] in seen):
            raise ValueError("Invalid proposal identity or review status.")
        if item["check"] != []:
            command(item["check"], "proposal check")
        seen.add(item["id"])
    return data


def propose(config):
    proposals = []
    for repo in config["repos"]:
        root = Path(repo["path"])
        tracked = set(git(root, "ls-files", "-z").stdout.split("\0")[:1500])
        commits = git(root, "log", "-20", "--format=%H", f"refs/heads/{repo['base']}", "--").stdout.splitlines()
        seen_notes, seen_goals = set(), set()
        # shortcut: explicit follow-ups, 20 commits/notes and one link hop; expand only with review evidence.
        for commit in commits:
            message = git(root, "show", "-s", "--format=%B", commit, "--").stdout
            if len(message.encode("utf-8")) > 128_000:
                continue
            sources = [("commit.txt", message, f"git:{commit}")]
            links = re.findall(r"\[\[([^\]\n]+)\]\]|\[[^\]\n]*\]\(([^)\n]+)\)", message)
            for wiki, markdown in links:
                target = unquote((wiki or markdown).split("|", 1)[0].split("#", 1)[0])
                if wiki and not Path(target).suffix:
                    target += ".md"
                if (target not in tracked or Path(target).suffix.lower() not in {".md", ".txt"}
                        or target in seen_notes or len(seen_notes) >= 20):
                    continue
                seen_notes.add(target)
                text = safe_text(root, target)
                if text is not None:
                    sources.append((target, text, f"git:{commit} -> {target}"))
            for relative, text, source in sources:
                for line, goal in followups(text, relative):
                    if goal in seen_goals or len(seen_goals) >= 50:
                        continue
                    evidence = f"{source}:{line}"
                    proposals.append({"id": task_id(repo["name"], goal, evidence),
                                      "repo": repo["name"], "title": goal[:100], "goal": goal,
                                      "evidence": evidence, "kind": "idea", "status": "proposed",
                                      "check": repo.get("check", [])})
                    seen_goals.add(goal)
    return validate_proposals({"version": 1, "proposals": proposals})
