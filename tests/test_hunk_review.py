import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "stow/scripts/hunk-review"
SHA = "a" * 40
# Each stub records its argv and stdin, then answers from the environment.
RECORD = """#!{python}
import json, os, sys
args = sys.argv[1:]
stdin = "" if sys.stdin.isatty() or "--stdin" not in args else sys.stdin.read()
with open(os.environ["CALLS"], "a") as calls:
    calls.write(json.dumps({{"tool": "{tool}", "args": args, "stdin": stdin}}) + "\\n")
"""
HUNK = RECORD + """
if "review" in args:
    print(os.environ["REVIEW"])
elif "list" in args:
    if os.environ.get("NO_SESSION"):
        sys.exit("no live hunk session")
    print(os.environ["NOTES"])
if "rm" in args and os.environ.get("RM_FAILS"):
    sys.exit("daemon gone")
"""
GH = RECORD + """
if args[:2] == ["pr", "view"]:
    if not os.environ.get("PR"):
        sys.exit('no pull requests found for branch "topic"')
    print(os.environ["PR"])
elif args[:2] == ["pr", "diff"]:
    print(os.environ["DIFF"])
elif args[1] == "graphql":
    path = next(a for a in args if a.startswith("path="))[5:]
    if path in os.environ.get("OUTSIDE", "").split():
        sys.exit("gh: line must be part of the diff")
    print("thread-id")
elif "-X" in args:
    print("created-review")
else:
    print(os.environ.get("PENDING", ""), end="")
"""


def note(note_id, path, line, body="fix this", side="newRange"):
    return {"noteId": note_id, "filePath": path, side: [line, line], "body": body}


class HunkReviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        tmp = Path(temporary.name).resolve()
        (tmp / "bin").mkdir()
        for tool, stub in (("hunk", HUNK), ("gh", GH)):
            (tmp / "bin" / tool).write_text(stub.format(python=sys.executable, tool=tool))
            (tmp / "bin" / tool).chmod(0o755)
        self.repo = tmp / "proj"
        self.repo.mkdir()
        self.state = tmp / "state/hunk-review"
        self.calls_file = tmp / "calls"
        self.env = dict(os.environ, HOME=str(tmp), XDG_STATE_HOME=str(tmp / "state"), CALLS=str(self.calls_file),
                        PATH=f"{tmp}/bin:{os.environ['PATH']}", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        self.git("init", "-q")
        (self.repo / "a.py").write_text("a\n")
        self.git("add", ".")
        self.git("commit", "-qm", "one")
        self.head = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def run_script(self, *args, notes=(), stdin="", pr=True, **env):
        env = dict(self.env, NOTES=json.dumps({"comments": list(notes)}), **env)
        # By default hunk shows the PR's own diff of every file with a note.
        paths = sorted({n["filePath"] for n in notes})
        patch = "@@ -1,3 +1,3 @@\n same\n middle\n-old\n+new  \n"
        stale = env.pop("STALE", {})
        env["DIFF"] = 'diff --git "a/q\\303\\251" "b/q\\303\\251"\n--- "a/q\\303\\251"\n+++ "b/q\\303\\251"\n' + patch + "".join(
            f"diff --git a/{p} b/{p}\nindex 1..2 100644\n--- a/{p}\t\n+++ b/{p}\t\n{patch}" for p in paths)
        env["REVIEW"] = json.dumps({"review": {"files": [
            {"path": p, "patch": patch.replace(*stale[p]) if p in stale else patch} for p in paths]}})
        if pr:
            env["PR"] = json.dumps({"number": 7, "url": "https://github.com/o/r/pull/7",
                                    "headRefOid": env.pop("PR_HEAD", self.head), "state": env.pop("PR_STATE", "OPEN")})
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.repo, env=env, input=stdin,
                              capture_output=True, text=True, timeout=10)

    def calls(self, tool):
        lines = self.calls_file.read_text().splitlines() if self.calls_file.exists() else []
        return [call for call in map(json.loads, lines) if call["tool"] == tool]

    def removed(self):
        return [call["args"][-1] for call in self.calls("hunk") if "rm" in call["args"]]

    def history(self):
        path = self.state / "history.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def posts(self):
        return [call["args"] for call in self.calls("gh") if "-X" in call["args"]]

    def test_upload_creates_a_pending_review_then_logs_and_removes_each_note(self):
        notes = [note("n1", "a.py", 1), note("n2", "b.py", 4, "old line", side="oldRange")]
        result = self.run_script("upload", "--yes", notes=notes)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--type user", " ".join(self.calls("hunk")[0]["args"]))
        [post] = self.posts()
        self.assertIn("repos/{owner}/{repo}/pulls/7/reviews", post)
        self.assertIn(f"commit_id={self.head}", post)
        self.assertFalse([arg for arg in post if "event" in arg])
        threads = [call["args"] for call in self.calls("gh") if call["args"][1] == "graphql"]
        self.assertEqual(len(threads), 2)
        for expected in ("review=created-review", "path=a.py", "body=fix this", "line=1", "side=RIGHT"):
            self.assertIn(expected, threads[0])
        self.assertIn("side=LEFT", threads[1])
        self.assertFalse([arg for call in self.calls("gh") for arg in call["args"] if "submitPullRequestReview" in arg])
        self.assertEqual(self.removed(), ["n1", "n2"])
        self.assertEqual([(h["target"], h["file"], h["line"], h["body"], h["repo"]) for h in self.history()],
                         [("https://github.com/o/r/pull/7", "a.py", 1, "fix this", str(self.repo)),
                          ("https://github.com/o/r/pull/7", "b.py", 4, "old line", str(self.repo))])
        self.assertTrue(all(h["ts"] for h in self.history()))

    def test_upload_reuses_an_existing_pending_review(self):
        result = self.run_script("upload", "--yes", notes=[note("n1", "a.py", 1)], PENDING="mine\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.posts(), [])
        self.assertIn("review=mine", [call["args"] for call in self.calls("gh") if call["args"][1] == "graphql"][0])

    def test_notes_outside_the_diff_stay_in_hunk(self):
        notes = [note("n1", "a.py", 1), note("n2", "far.py", 99), note("n3", "c.py", 2)]
        result = self.run_script("upload", "--yes", notes=notes, OUTSIDE="far.py")
        self.assertEqual(result.returncode, 1)
        self.assertIn("far.py:99", result.stderr)
        self.assertIn("part of the diff", result.stderr)
        self.assertEqual(self.removed(), ["n1", "n3"])
        self.assertEqual([h["file"] for h in self.history()], ["a.py", "c.py"])

    def test_a_note_on_a_file_hunk_shows_differently_from_the_pr_stays_in_hunk(self):
        notes = [note("n1", "a.py", 3), note("n2", "b.py", 3), note("n3", "c.py", 1), note("n4", "d.py", 3),
                 {"noteId": "n5", "filePath": "e.py", "newRange": [1, 3], "body": "all of it"}]
        stale = {"b.py": ("+new", "+newer"), "c.py": (" same", " other"), "d.py": ("new  ", "new"),
                 "e.py": (" middle", " muddle")}
        result = self.run_script("upload", "--yes", notes=notes, STALE=stale)
        self.assertEqual(result.returncode, 1)
        for path in ("b.py:3", "c.py:1", "d.py:3", "e.py:1"):
            self.assertIn(f"kept {path}: hunk's diff of this file is not the PR's", result.stderr)
        self.assertEqual((self.removed(), [h["file"] for h in self.history()]), (["n1"], ["a.py"]))

    def test_an_uploaded_note_hunk_cannot_remove_is_reported_not_dropped(self):
        result = self.run_script("upload", "--yes", notes=[note("n1", "a.py", 1), note("n2", "a.py", 2)], RM_FAILS="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("a.py:1 but it is still in hunk", result.stderr)
        self.assertEqual([h["line"] for h in self.history()], [1, 2])

    def test_an_uploaded_note_history_cannot_record_stays_in_hunk_and_the_rest_go_on(self):
        self.state.parent.mkdir()
        self.state.write_text("in the way")
        result = self.run_script("upload", "--yes", notes=[note("n1", "a.py", 1), note("n2", "a.py", 2)])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr.count("but it is still in hunk"), 2)
        self.assertEqual(self.removed(), [])

    def test_hunk_names_the_client_to_use(self):
        other = self.repo.parent / "bin/hunk-bundled"
        other.write_text(HUNK.format(python=sys.executable, tool="bundled"))
        other.chmod(0o755)
        self.save(f"{self.head}.json", {"comments": []})
        self.assertEqual(self.run_script("reveal", HUNK=str(other)).returncode, 0)
        self.assertEqual((len(self.calls("bundled")), self.calls("hunk")), (1, []))

    def test_upload_asks_first_and_only_y_posts(self):
        for answer, posted in (("n\n", False), ("", False), ("y\n", True)):
            self.calls_file.write_text("")
            result = self.run_script("upload", notes=[note("n1", "a.py", 1)], stdin=answer)
            self.assertIn("Upload 1 to PR #7? (y/n)", result.stdout)
            self.assertEqual(bool(self.posts()), posted, answer)
            self.assertEqual(self.removed(), ["n1"] if posted else [])

    def test_dry_run_prints_the_question_and_posts_nothing(self):
        result = self.run_script("upload", "--dry-run", notes=[note("n1", "a.py", 1), note("n2", "a.py", 2)])
        self.assertEqual((result.returncode, result.stdout), (0, "Upload 2 to PR #7?\n"))
        self.assertEqual([call["args"][:2] for call in self.calls("gh")], [["pr", "view"]])

    def test_upload_refuses_without_notes_a_session_or_an_open_pr(self):
        one = [note("n1", "a.py", 1)]
        for message, kwargs in (("no notes", {}),
                                ("no live hunk session", {"notes": one, "NO_SESSION": "1"}),
                                ("no pull requests found", {"notes": one, "pr": False}),
                                ("MERGED", {"notes": one, "PR_STATE": "MERGED"})):
            result = self.run_script("upload", "--yes", **kwargs)
            self.assertNotEqual(result.returncode, 0, message)
            self.assertIn(message, result.stderr)
        self.assertEqual(self.posts() + self.removed() + self.history(), [])

    def save(self, name, payload, repo="proj"):
        (self.state / repo).mkdir(parents=True, exist_ok=True)
        (self.state / repo / name).write_text(json.dumps(payload))

    def test_reveal_applies_the_notes_saved_for_head(self):
        comments = [{"filePath": "a.py", "hunk": 1, "summary": "why"}]
        self.save(f"7-{self.head}.json", {"base": "origin/main", "comments": comments})
        self.save(f"7-{SHA}.json", {"comments": [{"filePath": "other"}]})
        self.save(f"{self.head}.json", {"comments": []}, repo="elsewhere")
        result = self.run_script("reveal")
        self.assertEqual(result.returncode, 0, result.stderr)
        [applied] = self.calls("hunk")
        self.assertEqual(applied["args"], ["session", "comment", "apply", "--repo", str(self.repo), "--stdin", "--focus"])
        self.assertEqual(json.loads(applied["stdin"]), {"comments": comments})

    def test_a_worktree_finds_its_repos_notes(self):
        self.git("worktree", "add", "-q", "../tree")
        self.save(f"{self.head}.json", {"comments": []})
        result = subprocess.run([sys.executable, str(SCRIPT), "reveal"], cwd=self.repo.parent / "tree",
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reveal_fails_on_no_file_or_several(self):
        self.assertIn("no notes", self.run_script("reveal").stderr)
        self.save(f"{self.head}.json", {"comments": []})
        self.save(f"any-{self.head}.json", {"comments": []})
        result = self.run_script("reveal")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"any-{self.head}.json", result.stderr)
        self.assertEqual(self.calls("hunk"), [])

    def test_base_prints_the_saved_base_only_on_a_clean_tree(self):
        self.assertEqual(self.run_script("base").stdout.strip(), "")
        self.save(f"{self.head}.json", {"base": "origin/main", "comments": []})
        self.assertEqual(self.run_script("base").stdout, "origin/main\n")
        (self.repo / "a.py").write_text("dirty\n")
        self.assertEqual(self.run_script("base").stdout.strip(), "")

    def test_log_records_notes_sent_elsewhere(self):
        result = self.run_script("log", "agent", json.dumps({"comments": [note("n1", "a.py", 3, "hm")]}))
        self.assertEqual(result.returncode, 0, result.stderr)
        [entry] = self.history()
        self.assertEqual({key: entry[key] for key in ("repo", "target", "file", "line", "body")},
                         {"repo": str(self.repo), "target": "agent", "file": "a.py", "line": 3, "body": "hm"})


if __name__ == "__main__":
    unittest.main()
