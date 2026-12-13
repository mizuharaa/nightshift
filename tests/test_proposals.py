import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from nightshift.cli import main
from nightshift.proposals import propose, validate_proposals
from nightshift.project import task_id


class ProposalTest(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((Path(__file__).parent / "fixtures/proposals.json").read_text())
        self.temp = tempfile.TemporaryDirectory(prefix="nightshift-proposals-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        for name, text in self.fixture["notes"].items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.config = {"repos": [{"name": "fixture", "path": str(self.root),
                                  "base": "main", "check": ["python", "-m", "unittest"]}]}
        self.git = patch("nightshift.proposals.git", side_effect=self.fake_git).start()
        self.addCleanup(patch.stopall)

    def fake_git(self, root, *args):
        self.assertEqual(root, self.root)
        if args == ("ls-files", "-z"):
            text = "\0".join(name for name in self.fixture["notes"] if name != "untracked.md")
            text += "\0../outside.md"
        elif args == ("log", "-20", "--format=%H", "refs/heads/main", "--"):
            text = self.fixture["commit"]
        elif args == ("show", "-s", "--format=%B", self.fixture["commit"], "--"):
            text = self.fixture["message"]
        else:
            self.fail(f"Unexpected Git operation: {args}")
        return SimpleNamespace(stdout=text)

    def test_offline_evidence_and_schema(self):
        data = propose(self.config)
        self.assertEqual([p["goal"] for p in data["proposals"]], self.fixture["goals"])
        self.assertEqual(data, propose(self.config))
        self.assertEqual(validate_proposals(json.loads(json.dumps(data))), data)
        for item, source in zip(data["proposals"], [":3", " -> docs/handoff.md:2", " -> docs/design.md:3"]):
            self.assertEqual(item["evidence"], "git:" + self.fixture["commit"] + source)
            self.assertEqual(item["id"], task_id("fixture", item["goal"], item["evidence"]))
            self.assertEqual(item["status"], "proposed")
            self.assertEqual(item["kind"], "idea")
        self.assertEqual(set(data), {"version", "proposals"})

    def test_schema_rejects_malformed_or_executable_proposals(self):
        data = propose(self.config)
        invalid = [None, [], {}, dict(data, version=True), dict(data, version=2),
                   dict(data, proposals={}), dict(data, extra=1),
                   dict(data, proposals=data["proposals"] * 2)]
        for key, value in [("status", "approved"), ("kind", "todo"), ("evidence", ""),
                           ("repo", "../other"), ("id", "forged"), ("goal", 42),
                           ("title", "x" * 101), ("check", "echo run"),
                           ("check", ["python", "\0"]), ("check", None)]:
            changed = copy.deepcopy(data)
            changed["proposals"][0][key] = value
            invalid.append(changed)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_proposals(value)

    def test_empty_history_missing_check_and_candidate_cap(self):
        self.fixture["message"] = "Already completed work."
        self.assertEqual(propose(self.config), {"version": 1, "proposals": []})
        self.config["repos"][0].pop("check")
        self.fixture["message"] = "\n".join(f"TODO: follow up number {n}" for n in range(60))
        data = propose(self.config)
        self.assertEqual(len(data["proposals"]), 50)
        self.assertTrue(all(item["check"] == [] for item in data["proposals"]))
        self.fixture["commit"] = ""
        self.assertEqual(propose(self.config)["proposals"], [])

    def test_cli_prints_json_without_state_or_execution(self):
        with patch("nightshift.cli.load_config", return_value=self.config), \
                patch("nightshift.cli.connect") as database, \
                patch("nightshift.runner.execute") as execute, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--state", str(self.root / "state"), "propose"]), 0)
        self.assertEqual(json.loads(output.getvalue()), propose(self.config))
        database.assert_not_called()
        execute.assert_not_called()
        self.assertFalse((self.root / "state").exists())


if __name__ == "__main__":
    unittest.main()
