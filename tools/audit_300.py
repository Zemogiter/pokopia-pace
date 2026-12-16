"""Report candidate hook/field relocations using a trusted Recompia checkout.

Runs privately against the user's own decrypted main NSOs, not ROM contents
downloaded from the internet. Does not modify mod.toml, game files or saves.
"""
import argparse
import importlib
import json
from pathlib import Path
import pickle
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
OLD_ID = "76a489f3bd3642fa5e18bd83d32c98ba"
NEW_ID = "24b7f2793553d9d274609fdd0db4b90f"
GLOBALS = {"SaveRoot": 0x3561930, "TableMgr": 0x35618F0,
           "crop_roll_return": 0x7A4CBC}
FIELDS = {"skill_history": 0x6D82F0, "table_count": 0x2B70,
          "recipe_slot": 0x66, "recipe_output": 0x21, "recipe_result": 0x12,
          "recipe_wait": 0, "table_row_vfunc": 0x38, "row_lookup_vfunc": 0x30,
          "actor_character": 8, "character_flags": 0x10,
          "harvest_stack": 0x48}


def check_id(actual, expected):
    # NSO metadata sometimes includes the remaining bytes of the 32-byte ID.
    if isinstance(actual, bytes):
        actual = actual.hex()
    if not str(actual).lower().startswith(expected):
        raise ValueError(f"wrong main build ID: {actual!r}; expected {expected}")


def address(target, functions):
    if not target.startswith("main+"):
        target = functions[target]["at"]
    module, offset = target.split("+", 1)
    if module != "main":
        raise ValueError(f"unexpected module: {module}")
    return int(offset, 0)


def inspect_hooks(mp, old, new, manifest, functions, vmap):
    rows = []
    for hook in manifest["hooks"]["2.0.1"]:
        site = address(hook["target"], functions) + hook.get("offset", 0)
        old_word = old.word(site)
        if old_word != hook["word"]:
            raise ValueError(f'{hook["name"]}: old word mismatch at {site:#x}')
        candidate, evidence = mp.lookup(site)
        row = {"name": hook["name"], "old_site": hex(site),
               "old_word": hex(old_word), "evidence": evidence}
        if candidate is not None:
            if candidate % 4 or not new.text[0] <= candidate < new.text[1]:
                raise ValueError(f'{hook["name"]}: invalid code candidate {candidate:#x}')
            word = new.word(candidate)
            row.update(new_site=hex(candidate), new_word=hex(word),
                       exact_word=word == old_word,
                       same_opcode_skeleton=vmap.skeleton(word) == vmap.skeleton(old_word),
                       new_function_entry=any(candidate == s for s, _ in new.funcs))
        row["status"] = "manual register/control-flow review required"
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recompia", type=Path, required=True,
                        help="trusted local Recompia v0.25.5 source checkout")
    parser.add_argument("--old-main", type=Path, required=True)
    parser.add_argument("--new-main", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    upstream = args.recompia.resolve()
    sys.path.insert(0, str(upstream / "tools/version_map"))
    vmap = importlib.import_module("vmap")
    old_path, new_path = map(str, (args.old_main.resolve(), args.new_main.resolve()))
    old, new = vmap.Module(old_path), vmap.Module(new_path)
    check_id(old.build_id, OLD_ID)
    check_id(new.build_id, NEW_ID)
    with (upstream / "runtime/third_party/modtopia/mappings/2.0.1.toml").open("rb") as f:
        functions = tomllib.load(f)["functions"]
    with (ROOT / "mod.toml").open("rb") as f:
        manifest = tomllib.load(f)
    # Load only the temporary pickle generated in this process, never an
    # untrusted downloaded pickle. No game data is included in the JSON.
    data = vmap.build(old_path, new_path)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "map.pickle"
        with path.open("wb") as f:
            pickle.dump(data, f)
        mp = vmap.Map(str(path))
        hooks = inspect_hooks(mp, old, new, manifest, functions, vmap)
        globals_report = {}
        for name, offset in GLOBALS.items():
            candidate, evidence = mp.lookup(offset)
            globals_report[name] = {"old": hex(offset),
                                    "candidate": hex(candidate) if candidate is not None else None,
                                    "evidence": evidence}
        # Votes are clues only, especially for small/common immediates.
        votes = vmap.field_votes(data, sorted(set(FIELDS.values())), mods=(old, new))
        report = {"old_build": OLD_ID, "new_build": NEW_ID,
                  "hooks": hooks, "globals": globals_report,
                  "field_votes": {name: {"old": hex(value), "votes": [
                      [hex(k), n] for k, n in votes[value].most_common(5)]}
                      for name, value in FIELDS.items()}}
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Audit written to {args.out}; no hooks were automatically enabled.")


if __name__ == "__main__":
    main()
