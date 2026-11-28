# Clip index

Seed 777, exact poses, 2x real time. `goals` uses the engine Goal grammar (`part`, `seat`, `on`, `pose`) plus the part kind and start state.

| Video | Goal spec | Instruction | Result |
|---|---|---|---|
| bolt_and_nut_to_fixture_s777.mp4 | `{"part":"small_bolt","kind":"bolt_m16x50","start":"lying","seat":"bore_m16"}; {"part":"nut","kind":"nut_m30","start":"on_edge","seat":"hex_m30"} + large_bolt:bolt_m24x70:lying` | Insert the M16x50 bolt into the hole that matches its size, then seat the M30 nut in the hex pocket that matches its size. | OK, 348 steps |
| bolt_to_tray_s777.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"tray"}` | Pick up the M33 washer and place it in the tray. | OK, 112 steps |
| bolt_washer_hole_s777.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"bore_m30"}; {"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"bore_m30","on":"washer"}` | Place the M33 washer over the M30 hole, then put the M30x100 bolt through the M33 washer into the M30 hole. | OK, 261 steps |
| hex_m24_edge_s777.mp4 | `{"part":"nut","kind":"nut_m24","start":"on_edge","seat":"hex_m24"}` | Seat the M24 nut in the hex pocket that matches its size. | OK, 205 steps |
| hex_m24_flat_s777.mp4 | `{"part":"nut","kind":"nut_m24","start":"lying","seat":"hex_m24"}` | Seat the M24 nut in the hex pocket that matches its size. | OK, 97 steps |
| hex_m30_edge_s777.mp4 | `{"part":"nut","kind":"nut_m30","start":"on_edge","seat":"hex_m30"}` | Seat the M30 nut in the hex pocket that matches its size. | OK, 193 steps |
| hex_m30_flat_s777.mp4 | `{"part":"nut","kind":"nut_m30","start":"lying","seat":"hex_m30"}` | Seat the M30 nut in the hex pocket that matches its size. | OK, 94 steps |
| hex_m36_edge_s777.mp4 | `{"part":"nut","kind":"nut_m36","start":"on_edge","seat":"hex_m36"}` | Seat the M36 nut in the hex pocket that matches its size. | OK, 193 steps |
| hex_m36_flat_s777.mp4 | `{"part":"nut","kind":"nut_m36","start":"lying","seat":"hex_m36"}` | Seat the M36 nut in the hex pocket that matches its size. | OK, 95 steps |
| hole_m16_leaning_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"leaning","seat":"bore_m16"}` | Insert the M16x50 bolt into the hole that matches its size. | OK, 292 steps |
| hole_m16_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"lying","seat":"bore_m16"}` | Insert the M16x50 bolt into the hole that matches its size. | OK, 133 steps |
| hole_m16_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"standing","seat":"bore_m16"}` | Insert the M16x50 bolt into the hole that matches its size. | OK, 226 steps |
| hole_m24_leaning_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"leaning","seat":"bore_m24"}` | Insert the M24x70 bolt into the hole that matches its size. | OK, 273 steps |
| hole_m24_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"lying","seat":"bore_m24"}` | Insert the M24x70 bolt into the hole that matches its size. | OK, 136 steps |
| hole_m24_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"standing","seat":"bore_m24"}` | Insert the M24x70 bolt into the hole that matches its size. | OK, 302 steps |
| hole_m30_leaning_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"leaning","seat":"bore_m30"}` | Insert the M30x100 bolt into the hole that matches its size. | OK, 263 steps |
| hole_m30_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"bore_m30"}` | Insert the M30x100 bolt into the hole that matches its size. | OK, 160 steps |
| hole_m30_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"standing","seat":"bore_m30"}` | Insert the M30x100 bolt into the hole that matches its size. | OK, 300 steps |
| tray_m16_leaning_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"leaning","seat":"tray"}` | Pick up the M16x50 bolt and place it in the tray. | OK, 115 steps |
| tray_m16_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"lying","seat":"tray"}` | Pick up the M16x50 bolt and place it in the tray. | OK, 109 steps |
| tray_m16_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"standing","seat":"tray"}` | Pick up the M16x50 bolt and place it in the tray. | OK, 112 steps |
| tray_m24_leaning_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"leaning","seat":"tray"}` | Pick up the M24x70 bolt and place it in the tray. | OK, 110 steps |
| tray_m24_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"lying","seat":"tray"}` | Pick up the M24x70 bolt and place it in the tray. | OK, 109 steps |
| tray_m24_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"standing","seat":"tray"}` | Pick up the M24x70 bolt and place it in the tray. | OK, 109 steps |
| tray_m30_leaning_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"leaning","seat":"tray"}` | Pick up the M30x100 bolt and place it in the tray. | OK, 118 steps |
| tray_m30_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"tray"}` | Pick up the M30x100 bolt and place it in the tray. | OK, 109 steps |
| tray_m30_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"standing","seat":"tray"}` | Pick up the M30x100 bolt and place it in the tray. | OK, 109 steps |
| tray_nut24_edge_s777.mp4 | `{"part":"nut","kind":"nut_m24","start":"on_edge","seat":"tray"}` | Pick up the M24 nut and place it in the tray. | OK, 116 steps |
| tray_nut24_flat_s777.mp4 | `{"part":"nut","kind":"nut_m24","start":"lying","seat":"tray"}` | Pick up the M24 nut and place it in the tray. | OK, 114 steps |
| tray_nut30_edge_s777.mp4 | `{"part":"nut","kind":"nut_m30","start":"on_edge","seat":"tray"}` | Pick up the M30 nut and place it in the tray. | OK, 119 steps |
| tray_nut30_flat_s777.mp4 | `{"part":"nut","kind":"nut_m30","start":"lying","seat":"tray"}` | Pick up the M30 nut and place it in the tray. | OK, 113 steps |
| tray_nut36_edge_s777.mp4 | `{"part":"nut","kind":"nut_m36","start":"on_edge","seat":"tray"}` | Pick up the M36 nut and place it in the tray. | OK, 119 steps |
| tray_nut36_flat_s777.mp4 | `{"part":"nut","kind":"nut_m36","start":"lying","seat":"tray"}` | Pick up the M36 nut and place it in the tray. | OK, 114 steps |
| tray_washer_s777.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"tray"}` | Pick up the M33 washer and place it in the tray. | OK, 111 steps |
| traystand_m16_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"lying","seat":"tray","pose":"standing"}` | Stand the M16x50 bolt on its head in the tray. | OK, 244 steps |
| traystand_m16_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"standing","seat":"tray","pose":"standing"}` | Stand the M16x50 bolt on its head in the tray. | OK, 112 steps |
| traystand_m24_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"lying","seat":"tray","pose":"standing"}` | Stand the M24x70 bolt on its head in the tray. | OK, 253 steps |
| traystand_m24_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"standing","seat":"tray","pose":"standing"}` | Stand the M24x70 bolt on its head in the tray. | OK, 109 steps |
| traystand_m30_lying_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"tray","pose":"standing"}` | Stand the M30x100 bolt on its head in the tray. | OK, 251 steps |
| traystand_m30_standing_s777.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"standing","seat":"tray","pose":"standing"}` | Stand the M30x100 bolt on its head in the tray. | OK, 109 steps |
| washer_bolt_s777.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","on":"bolt"} + bolt:bolt_m30x100:standing` | Slide the M33 washer onto the M30x100 bolt that is standing up. | OK, 120 steps |
| washer_hole_s777.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"bore_m30"}` | Place the M33 washer over the M30 hole. | OK, 100 steps |
