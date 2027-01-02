"""Offline check for inline links in DAT's public onboarding pages.

Scope: repository paths, simple ATX headings, explicit HTML anchors and the
GitHub issue form link. Not a full GFM parser or external URL availability test.
"""
import posixpath
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = (
    "README.md", "README_en.md", "SUPPORT.md", "docs/README.md", "docs/FAQ.md",
    "docs/guides/claude-code.md", "docs/guides/codex.md",
    "examples/first-task/README.md", "examples/quick-demo/README.md",
    "examples/brownfield/README.md", "examples/experiment-run/README.md",
)
ISSUE_NEW = "https://github.com/s977043/dynamic-agent-topology/issues/new"
LINK = re.compile(r'\]\(\s*(?:<([^>]+)>|((?:[^()\s]|\([^()]*\))+))(?:\s+"[^"]*")?\s*\)')


def prose(text):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            if re.fullmatch(fence[0] + "{" + str(len(fence)) + ",}", line.strip()):
                fence = None
        elif match := re.match(r"^ {0,3}(`{3,}|~{3,})", line):
            fence = match[1]
        else:
            yield number, line


def anchors(text):
    seen = set()
    for _, line in prose(text):
        seen.update(re.findall(r"""<a\s+(?:id|name)=["']([^"']+)["']""", line))
        if match := re.match(r"^ {0,3}#{1,6}\s+(.+)", line):
            slug = re.sub(r"[^\w -]", "", match[1].strip().lower()).replace(" ", "-")
            candidate = slug
            suffix = 0
            while candidate in seen:
                suffix += 1
                candidate = f"{slug}-{suffix}"
            seen.add(candidate)
    return seen


def errors(source, text, files, load):
    for number, line in prose(text):
        for match in LINK.finditer(re.sub(r"(`+)(.+?)\1", "", line)):
            raw = match[1] or match[2]
            url = urlsplit(raw)
            fragment = unquote(url.fragment)
            if url._replace(query="", fragment="").geturl() == ISSUE_NEW:
                templates = parse_qs(url.query, keep_blank_values=True).get("template", [])
                template = templates[0] if len(templates) == 1 else ""
                if (not template or "/" in template or template == "config.yml"
                        or (source == "SUPPORT.md" and template != "first_use_feedback.yml")):
                    yield f"{source}:{number}: invalid template {raw}"
                    continue
                target = ".github/ISSUE_TEMPLATE/" + template
            elif url.scheme or url.netloc:
                continue
            else:
                path = unquote(url.path)
                if path.startswith("/"):
                    target = posixpath.normpath(path.lstrip("/"))
                else:
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
            if target not in files:
                if not fragment and (target == "." or any(f.startswith(target + "/") for f in files)):
                    continue
                yield f"{source}:{number}: missing target {raw}"
            elif fragment and target.endswith(".md") and fragment not in anchors(load(target)):
                yield f"{source}:{number}: missing anchor {raw}"


class PublicLinks(unittest.TestCase):
    def test_onboarding(self):
        # Match GitHub's case-sensitive paths even on case-insensitive filesystems.
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        files = set(tracked.decode().strip("\0").split("\0"))

        def load(name):
            path = (ROOT / name).resolve()
            self.assertTrue(path.is_relative_to(ROOT), name)
            return path.read_text(encoding="utf-8")

        failures = []
        for page in PAGES:
            self.assertIn(page, files)
            failures.extend(errors(page, load(page), files, load))
        self.assertFalse(failures, "\n".join(failures))

    def test_local_targets(self):
        files = {"docs/A.md": '## A B\n## A B\n<a id="demo"></a>', "README.md": ""}
        text = """[self](#demo) [duplicate](#a-b-1) [root](../README.md)
[case](a.md) [anchor](#typo) [outside](../../README.md)
~~~md
[example](missing)
~~~
`[example](missing)` [web](https://example.org/)"""
        self.assertEqual(list(errors("docs/A.md", text, files, files.get)), [
            "docs/A.md:2: missing target a.md",
            "docs/A.md:2: missing anchor #typo",
            "docs/A.md:2: missing target ../../README.md",
        ])

    def test_repository_root(self):
        files = {"docs/README.md": ""}
        text = "[root](../) [outside](../../)"
        self.assertEqual(list(errors("docs/README.md", text, files, files.get)), [
            "docs/README.md:1: missing target ../../",
        ])

    def test_support_form(self):
        files = {".github/ISSUE_TEMPLATE/" + name: "" for name in
                 ("first_use_feedback.yml", "config.yml", "bug_report.yml")}
        for suffix in ("?template=config.yml", "?template=bug_report.yml", "#fragment",
                       "?template=first_use_feedback.yml&template=config.yml"):
            with self.subTest(suffix=suffix):
                text = f"[feedback]({ISSUE_NEW}{suffix})"
                self.assertIn("invalid template", next(errors("SUPPORT.md", text, files, files.get)))

    def test_root_relative(self):
        files = {"README.md": ""}
        text = "[root](/README.md) [missing](/missing.md)"
        self.assertEqual(list(errors("docs/A.md", text, files, files.get)),
                         ["docs/A.md:1: missing target /missing.md"])

    def test_form_and_encoded_anchor(self):
        files = {"FAQ.md": "## 例", ".github/ISSUE_TEMPLATE/test.yml": ""}
        text = f"[FAQ](FAQ.md#%E4%BE%8B) [form]({ISSUE_NEW}?template=test.yml)"
        self.assertEqual(list(errors("README.md", text, files, files.get)), [])
        del files[".github/ISSUE_TEMPLATE/test.yml"]
        self.assertIn("missing target", next(errors("README.md", text, files, files.get)))


if __name__ == "__main__":
    unittest.main()
