# Pokopia 3.0.0 port — Issue #2

Status: **experimental movement-only candidate, not ready for release**.

## Sources and compatibility

* [Issue #2](https://github.com/imhlq/pokopia-pace/issues/2).
* Recompia v0.25.5: [2.0.1 mappings](https://github.com/Dittobyte/Recompia/blob/v0.25.5/runtime/third_party/modtopia/mappings/2.0.1.toml), [3.0.0 mappings](https://github.com/Dittobyte/Recompia/blob/v0.25.5/runtime/third_party/modtopia/mappings/3.0.0.toml), [version map](https://github.com/Dittobyte/Recompia/blob/v0.25.5/runtime/games/pkp/core/pkp_layout_v201.inc), [mapping tool](https://github.com/Dittobyte/Recompia/blob/v0.25.5/tools/version_map/vmap.py).
* Old main build: `76a489f3bd3642fa5e18bd83d32c98ba`.
  New main build: `24b7f2793553d9d274609fdd0db4b90f`.
* The mappings relocate named function entries; comments can retain obsolete
  displacements and registers. Entry mapping alone does not verify a mid-hook.
* The SDK 0.7 ABI is retained (newer SDK adds fields, older minor versions are
  supported). The existing mod ID, eight settings and 15 legacy hooks are
  unchanged; unrecognized game versions and stale MoveSpeed maps are rejected.
* The new table manager global is `main+0x36e3e38` (old `0x35618f0`);
  count/version offset changed from `0x2b70` to `0x2e50`.
  SaveRoot is now `main+0x36e3e78` (old `0x3561930`). These matches
  **do not** verify the table schema or save fields. In particular the new
  mapping comments out Recipe.result_item, Recipe.type and Save.skill_history
  as unplaced. Consequently no legacy save or recipe access runs on 3.0.0.

## Hook-by-hook status

| Hook | Old effective main offset | 3.0.0 evidence or blocker |
| --- | --- | --- |
| sprint_speed | 0x6d8ce4 | MoveSpeed entry relocated to 0x75a948; candidate 0x75b3b8 |
| run_speed | 0x6d8c50 | Same named entry; candidate 0x75b324 |
| construction_wait | 0x78909c | no exact site mapping |
| pokemon_spawn_check | 0x1b8c14 | no exact site mapping |
| pokemon_spawn_wait | 0x1ba774 | no exact site mapping |
| collection_drops | 0x79761c | Drops::Roll entry now 0x823b38, but exit hook, caller exclusion 0x7a4cbc, item IDs and stack ABI not confirmed |
| collection_harvest | 0x7a5730 | no exact site mapping / stack layout |
| collection_ripe_produce | 0x21ff28 | no exact site mapping / item register |
| food_buff | 0x588cf4 | no exact site mapping / effect layout |
| magnet_rise_list | 0xfaf164 | no exact site mapping / UI ABI |
| magnet_rise_wheel | 0x3e5510 | no exact site mapping / save flags |
| magnet_rise_wheel_slots | 0xfb5c54 | no exact site mapping / slot and save layouts |
| magnet_rise_select | 0x2f85f0 | version layout and main.sites relocate entry to 0x3277c0; disabled pending selector ABI and save flags |
| magnet_rise_drain | 0x2f4940 | no exact site mapping / register ABI |
| magnet_rise_action_pp | 0x2f99a0 | no exact site mapping / register ABI |

**Neither movement interior site has been verified against the new executable.**
The candidate uses the old offsets and exact words as a provisional test.
Recompia must refuse a mismatched hook plan; do not change a word just to make
it compile. Even if both words match, the surrounding registers and actor
layout still need verification. No other 3.0.0 hook is declared.

## Host test results

Linux x64 GCC, C11, -O2 -Wall -Wextra -Werror, shared-library ABI:
40,741 assertions for 2.0.1; 161 for 3.0.0 mocked movement; 7 for wrong mappings;
5 for unknown version. Four binary-independent Python audit tests passed.
Repeated the same checks with the test host compiled against the v0.25.5 SDK
0.12 header while keeping the mod on SDK 0.7; all passed. The actual Windows
Zig build, game hook-plan validation and real-game tests
have **not** run here. The host does not emulate native ARM64 instructions.

Repeat on Windows (Recompia's bundled Zig, Python 3.11+):

```powershell
python build.py --zig C:\path\to\zig.exe
python -m unittest discover -s tools -v
```

## Real-game checklist

0. Back up saves; test offline on Recompia v0.25.5, game 3.0.0. Replace the old
   Pace package, disable overlapping movement mods, approve and rebuild.
1. Confirm loader resolves MoveSpeed and both candidate words; if rejected,
   report the exact hook name, address, expected/actual word and launcher log.
2. If loaded, first use 1x for both movement settings and confirm normal
   walking, running, sprint, NPC movement, camera, and save/load.
3. Set run to 1.5x with sprint 1x, then reverse. Check ordinary walk, full-stick
   and sprint independently. Try 2x and return to 1x with live changes.
4. Verify crafting, collection, timers, food effects and Magnet Rise remain
   native, even with non-default Pace settings. No old save/table path should run.
5. Repeat 2.0.1 regression on the original supported host. Do not publish
   until the full hook/field audit and real-game checks pass.

## Completing the port with local game files

Use a trusted local Recompia v0.25.5 source checkout and your own extracted,
decrypted NSO `main` files from both versions. Do not upload game binaries.
The audit helper checks their build IDs and old hook words, runs upstream's
version mapper, reports candidates with original/new instruction words and
field votes, and **never edits the manifest or enables hooks**.

```powershell
python tools/audit_300.py --recompia C:\src\Recompia --old-main C:\dumps\201\main --new-main C:\dumps\300\main --out audit-300.json
```

Share the resulting address/word report (not the mains). Each relocation needs
a control-flow/register review. Confirm crafting table slot, vtable calls,
recipe output & duration fields, native recipe/item baselines and save flags
before enabling any dependent features. Repeated/small field-immediate votes
are not proof of a data structure layout.
