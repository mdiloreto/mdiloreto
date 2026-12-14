import contextlib
import io
import os
import sys
import json
import subprocess
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import rank_readme as rr  # noqa: E402

NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)
SECTIONS = ["Agents", "Cloud"]


def ago(days):
    return (NOW - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def repo(full, pushed=1, **kw):
    owner, name = full.split("/")
    base = {"full_name": full, "name": name, "owner": {"login": owner}, "html_url": f"https://github.com/{full}",
            "private": False, "visibility": "public", "archived": False, "fork": False,
            "description": "", "pushed_at": ago(pushed), "stargazers_count": 0, "forks_count": 0}
    base.update(kw)
    return base


class Fake:
    def __init__(self, repos, commits=None, releases=None):
        self._repos, self._commits, self._releases = repos, commits or {}, releases or {}

    def repos(self, owner):
        return [r for r in self._repos if r["owner"]["login"] == owner]

    def commit_count(self, full, since):
        return self._commits.get(full, 0)

    def releases(self, full):
        return self._releases.get(full, [])


def config(repos=None, **kw):
    cfg = {"owners": ["me"], "sections": SECTIONS, "default_section": "Agents", "exclude": [],
           "repos": repos or {}}
    cfg.update(kw)
    return cfg


def entry(full="me/a", pushed=1, **kw):
    e = rr.Entry(full, f"https://github.com/{full}", "Agents", "line", pushed=NOW - timedelta(days=pushed), **kw)
    return e


def scored(commits=0, releases=(), stars_forks=0, **kw):
    e = entry(**kw)
    rr.score(e, commits, list(releases), stars_forks, NOW)
    return e


class ScoreTest(unittest.TestCase):
    def test_post(self):
        self.assertEqual(scored(post="https://x").points["post"], 30)
        self.assertEqual(scored().points["post"], 0)

    def test_commits_capped(self):
        self.assertEqual(scored(commits=3).points["commits"], 0)
        self.assertEqual(scored(commits=50).points["commits"], 12)
        self.assertEqual(scored(commits=100).points["commits"], 25)
        self.assertEqual(scored(commits=400).points["commits"], 25)

    def test_recency_linear(self):
        self.assertEqual(scored(pushed=0).points["recency"], 20)
        self.assertEqual(scored(pushed=90).points["recency"], 10)
        self.assertEqual(scored(pushed=21).points["recency"], 18)
        self.assertEqual(scored(pushed=180).points["recency"], 0)
        self.assertEqual(scored(pushed=400).points["recency"], 0)

    def test_releases(self):
        self.assertEqual(scored().points["releases"], 0)
        self.assertEqual(scored(releases=[ago(200)]).points["releases"], 10)
        e = scored(releases=[ago(200), ago(40)])
        self.assertEqual(e.points["releases"], 15)
        self.assertEqual(e.raw["releases"], "2, latest 40d")

    def test_popularity_capped(self):
        self.assertEqual(scored(stars_forks=3).points["popularity"], 6)
        self.assertEqual(scored(stars_forks=50).points["popularity"], 10)

    def test_weight_and_total(self):
        e = scored(commits=20, weight=-3, post="https://x", pushed=0)
        self.assertEqual(e.points["weight"], -3)
        self.assertEqual(e.total, 30 + 5 + 20 - 3)


class OrderTest(unittest.TestCase):
    def order(self, *entries):
        return [e.full_name for e in sorted(entries, key=rr.sort_key)]

    def test_total_then_recency_then_name(self):
        hi = scored(full="me/hi", commits=10, pushed=50)
        lo = scored(full="me/lo", commits=1, pushed=50)
        self.assertEqual(self.order(lo, hi), ["me/hi", "me/lo"])
        recent = scored(full="me/zz", pushed=10)
        recent.total = 5
        older = scored(full="me/aa", pushed=20)
        older.total = 5
        self.assertEqual(self.order(older, recent), ["me/zz", "me/aa"])
        same_a, same_b = scored(full="me/b", pushed=10), scored(full="me/a", pushed=10)
        same_a.total = same_b.total = 5
        self.assertEqual(self.order(same_a, same_b), ["me/a", "me/b"])

    def test_pin_beats_score(self):
        strong = scored(full="me/strong", commits=25, post="https://x")
        pinned = scored(full="me/pinned", pinned=True)
        self.assertEqual(self.order(strong, pinned), ["me/pinned", "me/strong"])


class SelectTest(unittest.TestCase):
    def sel(self, repos, cfg=None):
        shown, dropped = rr.select(cfg or config(), repos, NOW)
        return {e.full_name: e for e in shown}, dropped

    def cur(self, *names, section="Agents"):
        return {n: {"section": section, "line": "curated"} for n in names}

    def test_private_never_shown(self):
        shown, dropped = self.sel([repo("me/p", private=True), repo("me/q", visibility="private")],
                                  config(self.cur("me/p", "me/q")))
        self.assertEqual(shown, {})
        self.assertEqual(dropped["me/p"][1], "private")

    def test_archived_dropped_and_reported(self):
        shown, dropped = self.sel([repo("me/old", archived=True)], config(self.cur("me/old")))
        self.assertEqual(shown, {})
        self.assertEqual(dropped["me/old"], ("me/old", "archived"))

    def test_forks(self):
        shown, _ = self.sel([repo("me/f1", fork=True), repo("me/f2", fork=True)], config(self.cur("me/f2")))
        self.assertEqual(list(shown), ["me/f2"])

    def test_excluded(self):
        shown, _ = self.sel([repo("me/x")], config(exclude=["Me/X"]))
        self.assertEqual(shown, {})

    def test_new_and_inactive(self):
        shown, _ = self.sel([repo("me/fresh", pushed=5, description="Shiny"),
                             repo("me/bare", pushed=30), repo("me/stale", pushed=31)])
        self.assertEqual(set(shown), {"me/fresh", "me/bare"})
        fresh = shown["me/fresh"]
        self.assertTrue(fresh.new)
        self.assertEqual((fresh.section, fresh.line), ("Agents", "Shiny"))
        self.assertEqual(rr.render_entry(shown["me/bare"]), "**[bare](https://github.com/me/bare)**")

    def test_unlisted_owner_ignored(self):
        shown, _ = self.sel([repo("other/x", pushed=1)])
        self.assertEqual(shown, {})

    def test_missing_curated_reported(self):
        _, dropped = self.sel([], config(self.cur("me/gone")))
        self.assertIn("me/gone", dropped)

    def test_curated_line_wins_and_case_insensitive(self):
        shown, _ = self.sel([repo("me/a", description="gh text")], config(self.cur("Me/A")))
        self.assertEqual(shown["me/a"].line, "curated")

    def test_unknown_default_section_is_error(self):
        with self.assertRaises(ValueError):
            self.sel([], config(default_section="Nope"))

    def test_unknown_section_is_error(self):
        with self.assertRaises(ValueError):
            self.sel([], config(self.cur("me/a", section="Nope")))


class RenderTest(unittest.TestCase):
    def test_entry_variants(self):
        e = entry("me/a", post="https://p", post_label="How")
        self.assertEqual(rr.render_entry(e), "**[a](https://github.com/me/a)** — line · [How](https://p)")

    def build(self, n):
        es = []
        for i in range(n):
            e = entry(f"me/r{i}")
            e.section = SECTIONS[i % 2]
            e.total = 100 - i
            es.append(e)
        return rr.render_block(sorted(es, key=rr.sort_key), SECTIONS)

    def test_top_five(self):
        block = self.build(7)
        highlights = block.split("## Agents")[0]
        self.assertEqual([l[:2] for l in highlights.splitlines() if l[:1].isdigit()],
                         ["1.", "2.", "3.", "4.", "5."])
        self.assertIn("r4", highlights)
        self.assertNotIn("r5", highlights)
        self.assertIn("r6", block)

    def test_fewer_than_five(self):
        highlights = self.build(3).split("## Agents")[0]
        self.assertEqual(len([l for l in highlights.splitlines() if l[:1].isdigit()]), 3)

    def test_sections_in_order_with_all_entries_and_empty_omitted(self):
        block = self.build(7)
        self.assertLess(block.index("## Agents"), block.index("## Cloud"))
        agents = block.split("## Agents")[1].split("## Cloud")[0]
        self.assertEqual([l.split("[")[1].split("]")[0] for l in agents.splitlines() if l.startswith("- ")],
                         ["r0", "r2", "r4", "r6"])
        e = entry()
        self.assertNotIn("## Cloud", rr.render_block([e], SECTIONS))


class BlockTest(unittest.TestCase):
    def test_preserves_outside(self):
        readme = f"head\r\n  \n{rr.START}\nold\n{rr.END}\ntail ✓\n\n"
        self.assertEqual(rr.replace_block(readme, "NEW"), f"head\r\n  \n{rr.START}\nNEW\n{rr.END}\ntail ✓\n\n")

    def test_bad_markers(self):
        for bad in ("none", f"{rr.START}\n", f"{rr.START}\n{rr.END}\n{rr.END}\n",
                    f"{rr.END}\n{rr.START}\n", f"{rr.START}\n{rr.START}\n{rr.END}\n"):
            with self.assertRaises(ValueError, msg=bad):
                rr.replace_block(bad, "x")


class RunTest(unittest.TestCase):
    CFG = """owners = ["me"]
sections = ["Agents", "Cloud"]
default_section = "Agents"
exclude = []
[repos."me/kept"]
section = "Cloud"
line = "Kept line"
[repos."me/gone"]
section = "Cloud"
line = "Gone line"
"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        quiet = contextlib.ExitStack()
        quiet.enter_context(contextlib.redirect_stdout(io.StringIO()))
        quiet.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.addCleanup(quiet.close)
        d = Path(self.tmp.name)
        self.cfg, self.readme, self.body, self.out = d / "p.toml", d / "README.md", d / "body.md", d / "out"
        self.cfg.write_text(self.CFG)
        self.readme.write_text(f"intro\n{rr.START}\nold [x](https://github.com/me/gone)\n{rr.END}\noutro\n")
        os.environ["GITHUB_OUTPUT"] = str(self.out)
        self.addCleanup(os.environ.pop, "GITHUB_OUTPUT", None)
        self.fake = Fake([repo("me/kept", pushed=3, stargazers_count=1),
                          repo("me/gone", archived=True),
                          repo("me/newbie", pushed=2, description="Brand new")],
                         commits={"me/kept": 7})

    def go(self):
        args = ["--config", str(self.cfg), "--readme", str(self.readme), "--now", NOW.isoformat(),
                "--write", "--body-out", str(self.body)]
        return rr.main(args, self.fake)

    def test_changed_then_unchanged(self):
        self.assertEqual(self.go(), 0)
        self.assertEqual(self.out.read_text(), "changed=true\n")
        text = self.readme.read_text()
        self.assertTrue(text.startswith("intro\n") and text.endswith(f"{rr.END}\noutro\n"))
        body = self.body.read_text()
        for needle in ("| Rank | Repository |", "highlight, new |", "### New: review the wording", "Brand new",
                       "### Dropped out", "me/gone: archived", "2026-06-01"):
            self.assertIn(needle, body)

        before = self.readme.read_bytes()
        self.body.unlink()
        self.out.unlink()
        self.assertEqual(self.go(), 0)
        self.assertEqual(self.out.read_text(), "changed=false\n")
        self.assertEqual(self.readme.read_bytes(), before)
        self.assertFalse(self.body.exists())

    def test_dry_run_writes_nothing(self):
        before = self.readme.read_bytes()
        self.assertTrue(rr.run(["--config", str(self.cfg), "--readme", str(self.readme),
                                "--now", NOW.isoformat()], self.fake))
        self.assertEqual(self.readme.read_bytes(), before)
        self.assertEqual(self.out.read_text(), "changed=true\n")

    def test_hostile_description_is_escaped_and_stable(self):
        hostile = "x <!-- ranked-projects:end --> <img src=y>"
        self.fake = Fake([repo("me/evil", pushed=1, description=hostile)])
        self.assertEqual(self.go(), 0)
        text = self.readme.read_text()
        self.assertEqual((text.count(rr.START), text.count(rr.END)), (1, 1))
        self.assertIn("x &lt;!-- ranked-projects:end --&gt; &lt;img src=y&gt;", text)
        self.assertNotIn("<img", text)
        self.assertIn("`x &lt;!--", self.body.read_text())
        self.out.unlink()
        self.assertEqual(self.go(), 0)
        self.assertEqual(self.out.read_text(), "changed=false\n")

    def test_errors_exit_nonzero(self):
        self.readme.write_text("no markers")
        self.assertEqual(self.go(), 1)


def proc(out="", code=0, err=""):
    return subprocess.CompletedProcess(["gh"], code, out, err)


class GhTest(unittest.TestCase):
    def patched(self, result):
        return mock.patch.object(rr.subprocess, "run", return_value=result)

    def test_repos_flattens_pages(self):
        with self.patched(proc(json.dumps([[{"n": 1}], [{"n": 2}, {"n": 3}]]))) as run:
            self.assertEqual(rr.Gh().repos("me"), [{"n": 1}, {"n": 2}, {"n": 3}])
        self.assertIn("--slurp", run.call_args.args[0])

    def test_commits_409_is_zero(self):
        with self.patched(proc(code=1, err="gh: Git Repository is empty. (HTTP 409)")):
            self.assertEqual(rr.Gh().commit_count("me/a", "2026-01-01T00:00:00Z"), 0)

    def test_commits_counts_items(self):
        with self.patched(proc(json.dumps([{}, {}, {}]))):
            self.assertEqual(rr.Gh().commit_count("me/a", "2026-01-01T00:00:00Z"), 3)

    def test_other_failure_raises(self):
        with self.patched(proc(code=1, err="gh: Not Found (HTTP 404)")):
            with self.assertRaises(RuntimeError):
                rr.Gh().commit_count("me/a", "2026-01-01T00:00:00Z")
            with self.assertRaises(RuntimeError):
                rr.Gh().releases("me/a")

    def test_releases_drop_drafts_and_unpublished(self):
        items = [{"draft": False, "published_at": "2026-01-01T00:00:00Z"},
                 {"draft": True, "published_at": "2026-02-01T00:00:00Z"},
                 {"draft": False, "published_at": None}]
        with self.patched(proc(json.dumps(items))):
            self.assertEqual(rr.Gh().releases("me/a"), ["2026-01-01T00:00:00Z"])


if __name__ == "__main__":
    unittest.main()
