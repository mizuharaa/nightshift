"""Read only the repositories the owner has listed. No model calls during scans."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tomllib

from .store import add_task, json_write, now, tasks

NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z")
SECRET = re.compile(r"(^|/)(\.env(?:\..*)?|credentials(?:\..*)?|secrets?(?:\..*)?|id_rsa|id_ed25519)$|\.(pem|key|p12|pfx)$", re.I)
TEXT_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".md", ".txt", ".java", ".c", ".h", ".cpp", ".cs", ".rb", ".sh"}


def command(value, label):
    if not isinstance(value, list) or not value or any(not isinstance(x, str) or not x or "\0" in x for x in value):
        raise ValueError(f"{label} must be a nonempty JSON array of command arguments.")
    return value


def git(repo, *args, check=True):
    result = subprocess.run(["git", "-c", "core.hooksPath=", "-C", str(repo), *args],
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=30, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    if check and result.returncode:
        raise ValueError(result.stderr.strip() or "Git command failed.")
    return result


def load_config(path):
    path = Path(path).resolve()
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or not isinstance(config.get("repos"), list):
        raise ValueError("Config needs a repos array; no repositories are discovered implicitly.")
    command(config.get("agent"), "agent")
    if not any("{prompt}" in part for part in config["agent"]):
        raise ValueError("agent must include a {prompt} argument.")
    names, roots = set(), set()
    for repo in config["repos"]:
        if not isinstance(repo, dict) or not NAME.fullmatch(str(repo.get("name", ""))):
            raise ValueError("Repository names must be short letters, numbers, dots, dashes or underscores.")
        if repo["name"] in names:
            raise ValueError("Repository names must be unique.")
        names.add(repo["name"])
        if not isinstance(repo.get("path"), str) or not repo["path"]:
            raise ValueError("Every repository needs a path.")
        root = (path.parent / repo["path"]).resolve()
        actual = Path(git(root, "rev-parse", "--show-toplevel").stdout.strip()).resolve()
        if root != actual or root in roots:
            raise ValueError("Use each repository root exactly once.")
        roots.add(root)
        repo["path"] = str(root)
        if "base" not in repo:
            repo["base"] = git(root, "symbolic-ref", "--short", "HEAD").stdout.strip()
        if not isinstance(repo["base"], str) or repo["base"].startswith("-"):
            raise ValueError("Invalid base branch.")
        git(root, "show-ref", "--verify", f"refs/heads/{repo['base']}")
        if repo.get("check"):
            command(repo["check"], "repo check")
    for name, default in (("max_tasks", 3), ("timeout_seconds", 900)):
        value = config.get(name, default)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer.")
        config[name] = value
    return config


def task_id(repo, goal, evidence=""):
    return hashlib.sha256(f"{repo}\0{goal}\0{evidence}".encode()).hexdigest()[:12]


def safe_text(root, relative):
    path = root / relative
    if SECRET.search(relative.replace("\\", "/")) or path.is_symlink():
        return None
    try:
        if not path.resolve().is_relative_to(root) or path.stat().st_size > 128_000:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def followups(text, relative):
    handoff = "handoff" in relative.lower()
    open_section = False
    for number, line in enumerate(text.splitlines(), 1):
        if handoff and line.startswith("#"):
            open_section = bool(re.search(r"next|unfinished|open work|remaining", line, re.I))
        prefix = r"^\s*(?:#+|//|/\*+|\*|<!--)\s*"
        if Path(relative).suffix in {".md", ".txt"}:
            prefix = r"^\s*(?:(?:#+|//|/\*+|\*|<!--)\s*|[-*]\s+)?"
        match = re.match(prefix + r"(?:TODO|FIXME)(?:\([^)]*\))?[: ]+(.{5,240})", line)
        goal = match.group(1).strip() if match else ""
        if not goal and handoff and open_section and re.match(r"\s*[-*] ", line):
            goal = line.strip()[2:242]
        if goal:
            yield number, goal


def scan(config, db, state):
    added = 0
    repositories = []
    for repo in config["repos"]:
        root = Path(repo["path"])
        files = git(root, "ls-files", "-z").stdout.split("\0")[:1500]
        dependencies = set()
        for manifest in ("package.json", "pyproject.toml"):
            text = safe_text(root, manifest)
            if not text:
                continue
            try:
                if manifest.endswith("json"):
                    data = json.loads(text)
                    dependencies.update(data.get("dependencies", {}))
                else:
                    data = tomllib.loads(text)
                    dependencies.update(re.split(r"[<>=!~ ;\[]", x)[0] for x in data.get("project", {}).get("dependencies", []))
            except (ValueError, TypeError):
                pass
        found = 0
        for relative in files:
            if not relative or Path(relative).suffix not in TEXT_SUFFIXES:
                continue
            text = safe_text(root, relative)
            if text is None:
                continue
            handoff = "handoff" in relative.lower()
            for number, goal in followups(text, relative):
                if found >= 50:
                    continue
                task = {"id": task_id(repo["name"], goal, relative), "repo": repo["name"],
                        "title": goal[:100], "goal": goal, "evidence": f"{relative}:{number}",
                        "kind": "handoff" if handoff else "todo", "check": repo.get("check", [])}
                added += add_task(db, task)
                found += 1
        repositories.append({"id": repo["name"], "dependencies": sorted(dependencies),
                             "scanned_files": len([p for p in files if p]), "candidate_count": found})
    json_write(Path(state) / "repositories.json", repositories)
    return added


def graph(db, state):
    path = Path(state) / "repositories.json"
    repos = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    nodes, edges, seen = [], [], set()
    for repo in repos:
        rid = "repo-" + repo["id"]
        nodes.append({"id": rid, "type": "repo", "label": repo["id"]})
        seen.add(rid)
        for dep in repo["dependencies"]:
            did = "dependency-" + hashlib.sha256(dep.encode()).hexdigest()[:12]
            if did not in seen:
                nodes.append({"id": did, "type": "dependency", "label": dep})
                seen.add(did)
            edges.append({"source": rid, "target": did, "type": "uses"})
    for task in tasks(db):
        rid = "repo-" + task["repo"]
        if rid not in seen:
            nodes.append({"id": rid, "type": "repo", "label": task["repo"]})
            seen.add(rid)
        tid = "task-" + task["id"]
        nodes.append({"id": tid, "type": "task", "label": task["title"], "status": task["status"]})
        edges.append({"source": rid, "target": tid, "type": "contains"})
    for lesson in db.execute("SELECT * FROM lessons ORDER BY id"):
        lid = f"lesson-{lesson['id']}"
        nodes.append({"id": lid, "type": "lesson", "label": lesson["text"]})
        edges.append({"source": "task-" + lesson["task_id"], "target": lid, "type": "learned"})
    return {"version": 1, "generated_at": now(), "nodes": nodes, "edges": edges}


def export_vault(db, state, destination):
    # Only our subfolder is written, never the user's existing vault notes or settings.
    vault = Path(destination).resolve() / "Nightshift"
    if vault.is_symlink():
        raise ValueError("The Nightshift export folder must not be a symlink.")
    marker = vault / ".nightshift-export.json"
    if vault.exists() and any(vault.iterdir()) and not marker.is_file():
        raise ValueError("Nightshift folder already contains unowned notes; choose a different vault.")
    vault.mkdir(parents=True, exist_ok=True)
    data = graph(db, state)
    targets = [vault / f"{node['id']}.md" for node in data["nodes"]] + [marker, vault / "README.md", vault / "graph.json"]
    if any(path.is_symlink() for path in targets):
        raise ValueError("Export target contains a symlink; no notes were written.")
    links = {}
    for edge in data["edges"]:
        links.setdefault(edge["source"], []).append(edge["target"])
        links.setdefault(edge["target"], []).append(edge["source"])
    for node in data["nodes"]:
        title = node["label"].replace("\n", " ").replace("\r", " ")
        content = f"# {title}\n\nType: {node['type']}\n"
        if node.get("status"):
            content += f"Status: {node['status']}\n"
        content += "\n" + "\n".join(f"- [[{other}]]" for other in links.get(node["id"], [])) + "\n"
        (vault / f"{node['id']}.md").write_text(content, encoding="utf-8")
    index = "# Nightshift\n\nGenerated local repository map. Review changes before merging.\n\n"
    index += "\n".join(f"- [[{node['id']}]]" for node in data["nodes"] if node["type"] == "repo") + "\n"
    (vault / "README.md").write_text(index, encoding="utf-8")
    json_write(vault / "graph.json", data)
    json_write(marker, {"version": 1, "generated_at": now()})
    return vault
