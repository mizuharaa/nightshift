import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from nightshift.cli import main
from nightshift.project import add_task, export_vault, graph, load_config, scan, task_id
from nightshift.runner import deadline, execute, learn_merged, publish, run
from nightshift.store import connect, runner_lock, tasks


class NightshiftTest(unittest.TestCase):
    def test_morning_needs_a_current_pick_and_separate_approval(self):
        args = ["--config", str(self.config_path), "--state", str(self.state)]
        path = self.state / "briefs" / "fixture.md"
        path.parent.mkdir()
        path.write_text("Avoid UI changes\n- [x] Done\n- [ ] Add a regression check", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(args + ["morning"]), 0)
            plan = json.loads((self.state / "morning.json").read_text(encoding="utf-8"))
            choice, = plan["choices"]
            self.assertEqual(choice["outcomes"], [])
            self.assertEqual(choice["goal"], "Add a regression check")
            self.assertFalse(tasks(self.db))
            path.write_text("Changed scope", encoding="utf-8")
            self.assertEqual(main(args + ["pick", choice["id"]]), 1)
            path.write_text(choice["brief"], encoding="utf-8")
            self.assertEqual(main(args + ["pick", choice["id"]]), 0)
            self.assertEqual(main(args + ["pick", choice["id"]]), 1)
            self.assertEqual(tasks(self.db)[0]["status"], "proposed")
            self.assertEqual(self.db.execute("SELECT instructions FROM task_briefs").fetchone()[0], choice["brief"])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="nightshift-test-")
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Nightshift test")
        (self.repo / "value.txt").write_text("before", encoding="utf-8")
        (self.repo / "app.py").write_text("# TODO: change the fixture value\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        (self.repo / "package.json").write_text('{"dependencies":{"shared-lib":"1"}}', encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.state = self.root / "state"
        self.db = connect(self.state)
        self.config = {
            "repos": [{"name": "fixture", "path": str(self.repo), "base": "main",
                       "check": [sys.executable, "-c", "from pathlib import Path; assert Path('value.txt').read_text() == 'after'"]}],
            "agent": [sys.executable, "-c", "from pathlib import Path; Path('value.txt').write_text('after')", "{prompt}"],
            "max_tasks": 3, "timeout_seconds": 10,
        }
        self.config_path = self.root / "config.json"
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True,
                              text=True, encoding="utf-8").stdout.strip()

    def approve(self, title="Make fixture correct"):
        identifier = task_id("fixture", title)
        add_task(self.db, {"id": identifier, "repo": "fixture", "title": title,
                           "goal": title, "check": self.config["repos"][0]["check"]})
        with self.db:
            self.db.execute("UPDATE tasks SET status='approved' WHERE id=?", (identifier,))
        return identifier

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = main(["--config", str(self.config_path), "--state", str(self.state), *args])
        return code, output.getvalue()

    def test_opencode_preset(self):
        path = self.root / "opencode.json"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--config", str(path), "init", "--agent", "opencode"]), 0)
        command = load_config(path)["agent"]
        self.assertIn(Path(command[0]).name, ("opencode", "opencode.exe"))
        self.assertEqual(command[1:], ["run", "{prompt}"])

    def test_plan_filters_secondary_choice_and_only_proposes_on_pick(self):
        path = self.state / "briefs" / "fixture.md"
        path.parent.mkdir()
        path.write_text("- [ ] [feature:large] Add search\n- [ ] [fix:small] Repair search focus")
        self.assertEqual(self.cli("plan", "--repo", "fixture", "--goal", "FOCUS",
                                  "--kind", "fix", "--size", "small")[0], 0)
        row, = json.loads((self.state / "tonight.json").read_text())["items"]
        self.assertEqual(row["goal"], "Repair search focus")
        self.assertFalse(tasks(self.db))
        self.assertEqual(self.cli("pick", row["id"])[0], 0)
        self.assertEqual(tasks(self.db)[0]["status"], "proposed")

    def test_muse_exports_filter_tasks_and_keep_private_instructions_local(self):
        path = self.state / "briefs" / "fixture.md"
        path.parent.mkdir()
        path.write_text("Private instructions\n- [ ] [fix:small] Search\n- [ ] [fix:large] Longer")
        for mode, flags in [("plan", ["--size", "small"]), ("morning", [])]:
            self.assertEqual(self.cli(mode, "--muse", *flags)[0], 0)
            raw = (self.state / f"muse-{mode}.json").read_text(encoding="utf-8")
            self.assertNotIn("Private instructions", raw)
            self.assertNotIn("Longer", raw)
            self.assertNotIn("value.txt", raw)
            packet = json.loads(raw)
            self.assertIn("advice only", packet["request"])
            entry, = packet["data"]["candidates" if mode == "plan" else "repos"]
            self.assertIn("Search", entry["goal"])
            self.assertFalse(tasks(self.db))

    def test_shift_scope_and_draft_budget(self):
        other = self.approve("Unrelated")
        first, second = self.approve("First"), self.approve("Second")
        path = self.root / "shift.json"
        def save(ids):
            path.write_text(json.dumps(dict(tasks=ids, until="07:00", max_prs=1)))
        with patch("nightshift.runner.run_task") as agent:
            for ids in ([], [first, first], [first, "000000000000"]):
                save(ids)
                self.assertEqual(self.cli("run", "--plan", str(path))[0], 1)
            save([second, first])
            self.assertEqual(self.cli("run", "--plan", str(path), "--discover")[0], 1)
            agent.assert_not_called()
            agent.return_value = dict(status="blocked", title="example", reason="example", repo="fixture",
                                      publish_attempted=True)
            self.assertEqual(self.cli("run", "--plan", str(path), "--publish")[0], 0)
            self.assertEqual([(c.args[4]["id"], c.args[-1]) for c in agent.call_args_list],
                             [(second, True), (first, False)])
            self.assertEqual(next(t for t in tasks(self.db) if t["id"] == other)["status"], "approved")

    def test_scan_is_read_only_deduplicated_and_proposed(self):
        before = self.git("status", "--porcelain")
        self.assertEqual(scan(self.config, self.db, self.state), 1)
        self.assertEqual(scan(self.config, self.db, self.state), 0)
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertEqual(tasks(self.db)[0]["status"], "proposed")
        self.assertIn("app.py:1", tasks(self.db)[0]["evidence"])
        self.assertTrue(any(n["label"] == "shared-lib" for n in graph(self.db, self.state)["nodes"]))

    def test_scanner_skips_secrets_and_only_tracks_allowlist(self):
        (self.repo / ".env").write_text("# TODO: must not read credentials", encoding="utf-8")
        (self.repo / "untracked.py").write_text("# TODO: must not scan untracked", encoding="utf-8")
        self.git("add", ".env")
        scan(self.config, self.db, self.state)
        self.assertEqual(len(tasks(self.db)), 1)

    def test_scanner_does_not_turn_source_fixture_strings_into_tasks(self):
        source = "source.write_text('# TODO: this is a test fixture')\n#TODO: this is real work\n"
        (self.repo / "fixture.py").write_text(source, encoding="utf-8")
        self.git("add", "fixture.py")
        scan(self.config, self.db, self.state)
        goals = [task["goal"] for task in tasks(self.db)]
        self.assertEqual(len(goals), 2)
        self.assertIn("this is real work", goals)
        self.assertFalse(any("test fixture" in goal for goal in goals))

    def test_config_rejects_duplicate_roots_and_bad_commands(self):
        self.assertEqual(load_config(self.config_path)["max_tasks"], 3)
        invalid = dict(self.config, agent="echo unsafe")
        self.config_path.write_text(json.dumps(invalid), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "array"):
            load_config(self.config_path)
        invalid = dict(self.config, repos=[self.config["repos"][0], dict(self.config["repos"][0], name="duplicate")])
        self.config_path.write_text(json.dumps(invalid), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly once"):
            load_config(self.config_path)

    def test_success_preserves_dirty_main_and_records_baseline_failure(self):
        identifier = self.approve()
        (self.repo / "private-note.txt").write_text("keep me", encoding="utf-8")
        (self.repo / "value.txt").write_text("dirty-main", encoding="utf-8")
        before = self.git("status", "--porcelain")
        data = run(self.config, self.db, self.state, max_tasks=1)
        self.assertEqual(data["counts"]["ready"], 1)
        result = data["tasks"][0]
        self.assertEqual(result["baseline"]["code"], 1)
        self.assertEqual(result["after"]["code"], 0)
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertEqual((self.repo / "value.txt").read_text(), "dirty-main")
        self.assertTrue(Path(result["worktree"]).is_dir())
        self.assertEqual(self.git("show", f"{result['branch']}:value.txt"), "after")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--config", str(self.config_path), "--state", str(self.state), "morning"]), 0)
        plan = json.loads((self.state / "morning.json").read_text(encoding="utf-8"))
        review, = plan["choices"][0]["reviews"]
        self.assertEqual(review["branch"], result["branch"])
        self.assertEqual(review["commit"], result["commit"])
        self.assertEqual(review["files"], ["value.txt"])
        self.assertNotIn("worktree", review)
        self.assertIn("`value.txt`", (self.state / "REVIEW.md").read_text(encoding="utf-8"))
        self.assertEqual(tasks(self.db)[0]["id"], identifier)
        self.assertIn("git merge --no-ff", (self.state / "REVIEW.md").read_text())

    def test_failing_after_check_is_not_committed(self):
        self.approve()
        self.config["agent"][2] = "from pathlib import Path; Path('value.txt').write_text('wrong')"
        data = run(self.config, self.db, self.state)
        result = data["tasks"][0]
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "After check failed.")
        self.assertNotIn("commit", result)

    def test_no_change_never_publishes(self):
        self.config["repos"][0]["check"] = [sys.executable, "-c", "pass"]
        self.config["agent"][2] = "pass"
        self.approve()
        with patch("nightshift.runner.publish") as publishing:
            data = run(self.config, self.db, self.state, publish_pr=True)
        self.assertEqual(data["counts"]["no-change"], 1)
        publishing.assert_not_called()

    def test_limit_stops_before_second_task(self):
        self.approve("First")
        self.approve("Second")
        self.config["agent"][2] = "print('usage limit reached')"
        data = run(self.config, self.db, self.state)
        self.assertEqual(len(data["tasks"]), 1)
        self.assertIn("usage or rate limit", data["run"]["reason"])
        self.assertEqual(sum(t["status"] == "approved" for t in tasks(self.db)), 1)

    def test_task_cap_leaves_queue_for_resume(self):
        self.approve("First")
        self.approve("Second")
        first = run(self.config, self.db, self.state, max_tasks=1)
        second = run(self.config, self.db, self.state, max_tasks=1)
        self.assertEqual(first["counts"]["ready"], 1)
        self.assertEqual(second["counts"]["ready"], 1)
        self.assertNotEqual(first["tasks"][0]["branch"], second["tasks"][0]["branch"])

    def test_stop_and_resume_are_explicit(self):
        self.approve()
        self.assertEqual(self.cli("stop")[0], 0)
        with self.assertRaisesRegex(ValueError, "stop requested"):
            run(self.config, self.db, self.state)
        self.assertEqual(self.cli("resume")[0], 0)
        self.assertFalse((self.state / "STOP").exists())
        self.assertEqual(run(self.config, self.db, self.state)["counts"]["ready"], 1)

    def test_deadline_validation_and_active_cancellation(self):
        past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        with self.assertRaisesRegex(ValueError, "deadline reached"):
            run(self.config, self.db, self.state, until=past)
        with self.assertRaises(ValueError):
            deadline("2026-01-01T07:00:00")
        result = execute([sys.executable, "-c", "import time; time.sleep(30)"], self.repo,
                         self.state / "deadline.log", self.state, time.time() + .3, 20)
        self.assertEqual(result["reason"], "deadline reached")
        self.assertLess(result["seconds"], 8)

    def test_morning_deadline_uses_target_day_local_offset(self):
        class BeforeFallback(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 10, 31, 23, 30)

        with patch("nightshift.runner.datetime", BeforeFallback):
            self.assertEqual(deadline("07:00"), datetime(2026, 11, 1, 7).timestamp())

    def test_stop_terminates_active_command(self):
        timer = threading.Timer(.3, lambda: (self.state / "STOP").write_text("stop"))
        timer.start()
        try:
            result = execute([sys.executable, "-c", "import time; time.sleep(30)"], self.repo,
                             self.state / "stop.log", self.state, None, 20)
        finally:
            timer.join()
        self.assertEqual(result["reason"], "stop requested")
        self.assertLess(result["seconds"], 8)

    def test_timeout_and_missing_executable(self):
        result = execute([sys.executable, "-c", "import time; time.sleep(30)"], self.repo,
                         self.state / "timeout.log", self.state, None, .2)
        self.assertEqual(result["reason"], "command timed out")
        missing = execute([str(self.root / "no-such-executable")], self.repo,
                          self.state / "missing.log", self.state, None, 2)
        self.assertIsNone(missing["code"])
        self.assertTrue(missing["reason"])

    def test_runner_lock_prevents_overlapping_runs(self):
        with runner_lock(self.state):
            with self.assertRaisesRegex(ValueError, "already active"):
                with runner_lock(self.state):
                    self.fail("second lock should not be acquired")
            self.assertEqual(self.cli("resume")[0], 1)

    def test_interrupted_tasks_are_preserved_and_require_retry(self):
        identifier = self.approve()
        with self.db:
            self.db.execute("UPDATE tasks SET status='running' WHERE id=?", (identifier,))
        data = run(self.config, self.db, self.state)
        self.assertEqual(data["tasks"], [])
        self.assertEqual(tasks(self.db)[0]["status"], "interrupted")
        self.assertEqual(self.cli("retry", identifier)[0], 0)
        self.assertEqual(tasks(self.db)[0]["status"], "approved")

    def test_vault_exports_links_and_preserves_existing_notes(self):
        scan(self.config, self.db, self.state)
        identifier = tasks(self.db)[0]["id"]
        self.assertEqual(self.cli("feedback", identifier, "--lesson", "Use the smallest check", "--evidence", "Human review of fixture")[0], 0)
        vault = self.root / "vault"
        vault.mkdir()
        note = vault / "Personal.md"
        note.write_text("untouched", encoding="utf-8")
        output = export_vault(self.db, self.state, vault)
        self.assertEqual(note.read_text(), "untouched")
        self.assertIn(f"[[task-{identifier}]]", (output / "repo-fixture.md").read_text())
        self.assertTrue(any(n["type"] == "lesson" for n in graph(self.db, self.state)["nodes"]))
        self.assertNotIn(str(self.repo), (output / "graph.json").read_text())

    def test_sensitive_file_is_not_committed(self):
        self.approve()
        self.config["agent"][2] += "; Path('.env').write_text('private=value')"
        data = run(self.config, self.db, self.state)
        self.assertEqual(data["tasks"][0]["status"], "blocked")
        self.assertIn("Sensitive", data["tasks"][0]["reason"])
        self.assertNotIn("commit", data["tasks"][0])

    def test_publish_failure_retains_branch_and_is_not_reported_ready(self):
        self.approve()
        with patch("nightshift.runner.publish", return_value="Draft PR failed after push; branch is on the remote."):
            data = run(self.config, self.db, self.state, publish_pr=True)
        self.assertEqual(data["tasks"][0]["status"], "needs-review")
        self.assertIn("commit", data["tasks"][0])

    def test_real_publisher_argv_is_draft_and_no_merge(self):
        log_dir = self.state / "pr"
        log_dir.mkdir()
        pr_log = log_dir / "pr.log"
        pr_log.write_text("https://github.com/example/project/pull/1\n", encoding="utf-8")
        result = {"baseline": {"code": 1}, "after": {"code": 0}, "diff": "1 file changed"}
        task = {"title": "Fix test", "goal": "Fix the test"}
        with patch("nightshift.runner.execute", side_effect=[{"code": 0, "reason": "", "log": str(pr_log)}, {"code": 0, "reason": "", "log": str(pr_log)}]) as command:
            error = publish(self.repo, self.config["repos"][0], "nightshift/test", task, result, self.state, None, 2, log_dir)
        self.assertEqual(error, "")
        self.assertIn("--draft", command.call_args_list[1].args[0])
        self.assertIn("--body-file", command.call_args_list[1].args[0])
        self.assertTrue(result["pr_url"].endswith("/1"))
        self.assertFalse(any("merge" in call.args[0] for call in command.call_args_list))

    def test_cli_approval_requires_check_and_known_repo(self):
        code, _ = self.cli("add", "unknown", "Fix", "--goal", "Fix something")
        self.assertEqual(code, 1)
        self.config["repos"][0].pop("check")
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")
        self.assertEqual(self.cli("add", "fixture", "Fix", "--goal", "Fix something")[0], 0)
        identifier = tasks(self.db)[0]["id"]
        self.assertEqual(self.cli("approve", identifier)[0], 1)
        self.assertEqual(self.cli("approve", identifier, "--check", json.dumps([sys.executable, "-c", "pass"]))[0], 0)

    def test_discovery_is_opt_in_and_does_not_repeat_completed_tasks(self):
        self.assertEqual(run(self.config, self.db, self.state)["tasks"], [])
        first = run(self.config, self.db, self.state, discover=True)
        self.assertEqual(first["counts"]["ready"], 1)
        second = run(self.config, self.db, self.state, discover=True)
        self.assertEqual(second["tasks"], [])

    def test_discovery_never_promotes_manual_ideas_or_tasks_without_checks(self):
        add_task(self.db, {"id": "manual", "repo": "fixture", "title": "Unapproved idea", "goal": "Different task", "check": [sys.executable, "-c", "pass"]})
        self.config["repos"][0].pop("check")
        result = run(self.config, self.db, self.state, discover=True)
        self.assertEqual(result["tasks"], [])
        self.assertTrue(all(t["status"] == "proposed" for t in tasks(self.db)))

    def test_merged_evidence_is_recorded_once(self):
        self.approve()
        result = run(self.config, self.db, self.state)["tasks"][0]
        self.assertEqual(learn_merged(self.config, self.db), 0)
        self.git("merge", "--ff-only", result["branch"])
        self.assertEqual(learn_merged(self.config, self.db), 1)
        self.assertEqual(learn_merged(self.config, self.db), 0)
        self.assertEqual(tasks(self.db)[0]["status"], "merged")

    def test_vault_refuses_unowned_folder(self):
        vault = self.root / "vault" / "Nightshift"
        vault.mkdir(parents=True)
        (vault / "README.md").write_text("Keep my note", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unowned"):
            export_vault(self.db, self.state, vault.parent)
        self.assertEqual((vault / "README.md").read_text(), "Keep my note")

    def test_baseline_generated_files_do_not_become_agent_commits(self):
        self.config["repos"][0]["check"] = [sys.executable, "-c", "from pathlib import Path; Path('generated.txt').write_text('build output')"]
        self.approve()
        result = run(self.config, self.db, self.state)["tasks"][0]
        self.assertIn("Baseline check changed files", result["reason"])
        self.assertNotIn("agent", result)

    def test_watch_exits_at_deadline_with_empty_queue(self):
        until = (datetime.now(timezone.utc) + timedelta(seconds=.3)).isoformat()
        result = run(self.config, self.db, self.state, watch=True, until=until, poll_seconds=.05)
        self.assertEqual(result["tasks"], [])
        self.assertEqual(result["run"]["reason"], "deadline reached")

    def test_stop_terminates_child_process_tree(self):
        marker = self.root / "child-survived.txt"
        child_code = f"import time; from pathlib import Path; time.sleep(2); Path({str(marker)!r}).write_text('bad')"
        parent_code = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child_code!r}]); time.sleep(30)"
        result = execute([sys.executable, "-c", parent_code], self.repo,
                         self.state / "tree.log", self.state, time.time() + .4, 10)
        self.assertEqual(result["reason"], "deadline reached")
        time.sleep(2)
        self.assertFalse(marker.exists(), "child process survived cancellation")

    def test_publisher_empty_output_is_not_a_fake_success(self):
        log_dir = self.state / "pr-empty"
        log_dir.mkdir()
        pr_log = log_dir / "pr.log"
        pr_log.write_text("", encoding="utf-8")
        result = {"baseline": {"code": 1}, "after": {"code": 0}, "diff": "1 file changed"}
        task = {"title": "Fix", "goal": "Fix"}
        with patch("nightshift.runner.execute", return_value={"code": 0, "reason": "", "log": str(pr_log)}):
            error = publish(self.repo, self.config["repos"][0], "nightshift/test", task, result, self.state, None, 2, log_dir)
        self.assertIn("no recognizable URL", error)
        self.assertNotIn("pr_url", result)

    def test_agent_cannot_turn_direct_check_script_green_by_rewriting_it(self):
        (self.repo / "check.py").write_text("assert False, 'fixture bug'\n", encoding="utf-8")
        self.git("add", "check.py")
        self.git("commit", "-m", "add check entrypoint")
        self.config["repos"][0]["check"] = [sys.executable, "check.py"]
        self.config["agent"][2] = "from pathlib import Path; Path('check.py').write_text('pass')"
        self.approve()
        result = run(self.config, self.db, self.state)["tasks"][0]
        self.assertEqual(result["status"], "blocked")
        self.assertIn("check entrypoint", result["reason"])
        self.assertNotIn("after", result)
        self.assertNotIn("commit", result)


if __name__ == "__main__":
    unittest.main()
