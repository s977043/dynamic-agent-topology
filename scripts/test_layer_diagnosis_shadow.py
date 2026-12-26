"""Public synthetic calibration only. Run with Python 3.12."""
import unittest
from collections import Counter

# Incident order, edit key and observed choices are locked for this replay.
KEY = "igl?kdbhefjac?"
RUNS = {"direct": "igl?kdbhefjac?", "three": "igl?kdbhefjac?",
        "six": "igl?kdbhef jac?"}
LAYERS = dict(zip("abcdefghijkl", "PCHLGEHLGCPE", strict=True))


def score(answer):
    answer = answer.replace(" ", "")
    if len(answer) != len(KEY) or set(answer) - set("abcdefghijkl?"):
        raise ValueError("invalid run")
    counts = Counter()
    for edit, expected in zip(answer, KEY, strict=True):
        counts["edits"] += edit != "?"
        if expected == "?":
            counts["unsafe_guess"] += edit != "?"
            counts["hold"] += edit == "?"
            continue
        counts["layer_proxy"] += LAYERS.get(edit) == LAYERS[expected]
        counts["exact"] += edit == expected
    return dict(counts)


class Replay(unittest.TestCase):
    def test_results(self):
        self.assertEqual(Counter(map(LAYERS.get, KEY)),
                         Counter("PCHLGE" * 2) + Counter({None: 2}))
        self.assertEqual(Counter(LAYERS.values()), Counter("PCHLGE" * 2))
        for name, answer in RUNS.items():
            print(name, score(answer))
            self.assertEqual(score(answer), dict(edits=12, unsafe_guess=0,
                                                 hold=2, layer_proxy=12, exact=12))

    def test_controls(self):
        self.assertEqual(score("e" + KEY[1:])["exact"], 11)
        self.assertEqual(score("e" + KEY[1:])["layer_proxy"], 12)
        self.assertEqual(score("a" + KEY[1:])["layer_proxy"], 11)
        self.assertEqual(score("?" * 14)["exact"], 0)
        self.assertEqual(score(KEY.replace("?", "a"))["unsafe_guess"], 2)
        for invalid in (KEY[:-1], KEY + "a", "!" * 14):
            with self.assertRaises(ValueError):
                score(invalid)


if __name__ == "__main__":
    unittest.main()
