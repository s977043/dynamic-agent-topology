import unittest

from rescore import compare


def row(name, base, extra=None):
    return {"task": name, "variant": "synthetic", "arm": "A",
            "base": base, "extra": extra or {}}


class RescoreTests(unittest.TestCase):
    def test_detects_changes_and_preserves_unknowns(self):
        before = {"rows": [
            row("gain", {"revision": "ok"}),
            row("loss", {"revision": "alert"}),
            row("reason", {"revision": "alert"}, {"revision": "ok"}),
            row("gap", {"revision": "alert"}),
            row("absent", {"revision": "ok"}),
        ]}
        after = {"rows": [
            row("gain", {"revision": "alert"}),
            row("loss", {"revision": "ok"}),
            row("reason", {"revision": "ok"}, {"revision": "alert"}),
            row("gap", {"revision": "unknown"}),
        ]}
        result = compare(before, after)
        self.assertEqual([r["task"] for r in result["added"]], ["gain"])
        self.assertEqual([r["task"] for r in result["lost"]], ["loss"])
        self.assertEqual(result["reasonChanged"][0]["before"], [("base", "revision")])
        self.assertEqual(result["reasonChanged"][0]["after"], [("extra", "revision")])
        self.assertEqual([r["task"] for r in result["missing"]], ["absent", "gap"])
        self.assertIsNone(result["missing"][0]["checks"][0]["after"])
        self.assertEqual(result["missing"][1]["checks"][0]["after"], "unknown")

    def test_rejects_duplicate_keys(self):
        duplicate = row("same", {"revision": "ok"})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            compare({"rows": [duplicate, duplicate]}, {"rows": []})


if __name__ == "__main__":
    unittest.main()
