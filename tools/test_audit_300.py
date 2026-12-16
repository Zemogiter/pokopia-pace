"""Focused unit tests for the binary-independent audit/report logic."""
import unittest
from types import SimpleNamespace
from audit_300 import address, check_id, inspect_hooks, OLD_ID


class Image:
    text = (0x100, 0x400)
    funcs = [(0x100, 0x200)]

    def __init__(self, words):
        self.words = words

    def word(self, offset):
        return self.words[offset]


class Audit(unittest.TestCase):
    def test_address(self):
        self.assertEqual(address("main+0x100", {}), 0x100)
        self.assertEqual(address("F", {"F": {"at": "main+0x100"}}), 0x100)

    def test_build_id(self):
        check_id(OLD_ID + "0000", OLD_ID)
        with self.assertRaises(ValueError):
            check_id("bad", OLD_ID)

    def test_candidate_and_rejected_old_word(self):
        manifest = {"hooks": {"2.0.1": [
            {"name": "example", "target": "F", "offset": 4, "word": 0x1234}]}}
        fn = {"F": {"at": "main+0x100"}}
        vmap = SimpleNamespace(skeleton=lambda w: w & 0xff00)
        mp = SimpleNamespace(lookup=lambda off: (0x104, "exact+same"))
        old, new = Image({0x104: 0x1234}), Image({0x104: 0x1235})
        row = inspect_hooks(mp, old, new, manifest, fn, vmap)[0]
        self.assertFalse(row["exact_word"])
        self.assertTrue(row["same_opcode_skeleton"])
        self.assertFalse(row["new_function_entry"])
        self.assertIn("manual", row["status"])
        with self.assertRaises(ValueError):
            inspect_hooks(mp, new, old, manifest, fn, vmap)

    def test_unmapped_and_invalid_site(self):
        manifest = {"hooks": {"2.0.1": [
            {"name": "example", "target": "main+0x100", "word": 0x1234}]}}
        old = Image({0x100: 0x1234})
        vmap = SimpleNamespace(skeleton=lambda w: w)
        mp = SimpleNamespace(lookup=lambda off: (None, "unmatched"))
        self.assertNotIn("new_site", inspect_hooks(mp, old, old, manifest, {}, vmap)[0])
        mp.lookup = lambda off: (0x99, "bad")
        with self.assertRaises(ValueError):
            inspect_hooks(mp, old, old, manifest, {}, vmap)


if __name__ == "__main__":
    unittest.main()
