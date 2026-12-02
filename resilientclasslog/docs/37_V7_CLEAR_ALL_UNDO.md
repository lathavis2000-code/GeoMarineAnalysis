# 37 V7 Clear all has Undo

On top of fix round 2 (docs/36_V7_FIX_LOG2.md), which already guards every two-tap button against a quick double tap (D1) and a double tap on the demo Undo (D2). Docs/35 asked for D1 "ideally also give Clear all an Undo"; this adds it. Edited: `starter/ai_class_log_v7_proposed.html` (`wipeAll`, new `undoWipe`, toast, click handler), new `app_tests/v7_clearall_undo.mjs`, and two-tap waits in `v7_T2_E_commands.mjs` and `v7_T2_H_misc.mjs` (E3, E4, E6, H2 still tapped twice with no pause, which the round-2 guard now ignores; no assertion changed).

## Change

Clear all keeps a copy of what it removes (the stored data, the demo, the demo form and the source). The toast "All data cleared." has an Undo for its 6 s. Undo writes the data back to storage, so it survives a reload, and brings back the demo and the source. Copies of unreadable data that Clear all removes are not brought back. After 6 s the copy is dropped and the clear is final.

## Tests

`v7_clearall_undo.mjs` 16/0: double taps on Clear all, Remove class and Delete change nothing; two deliberate taps clear; Undo (also double-tapped) brings back 19 entries and 2 classes, also after a reload; the Undo is gone after 6 s and the data stay cleared; Clear all from the demo, then Undo, restores the same demo and the 20 entries; a double tap on the demo Undo restores it once.

Also green on this file: smoke 109, fix_misc 52, T1_A 711, T1_D 1263, T2_A 1575, T2_B 552, T2_E 2182, T2_G 220, T2_H 644, T3_commands 1613, T3_edge 1348, T3_words 394. `v7_T1_B_log_resilience` 942/5: the same 5 failures on the round-2 file without this change (its expected progress text predates "in the last 8 weeks").
