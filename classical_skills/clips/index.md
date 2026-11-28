# Clip index

Seed 100, exact poses, 2x real time. `goals` uses the engine Goal grammar (`part`, `seat`, `on`, `pose`) plus the part kind and start state.

| Video | Goal spec | Instruction | Result |
|---|---|---|---|
| bolt_washer_hole_s100.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"bore_m30"}; {"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"bore_m30","on":"washer"}` | Place the M33 washer over the M30 hole, then put the M30x100 bolt through the M33 washer into the M30 hole. | OK, 238 steps |
| hex_m24_edge_s100.mp4 | `{"part":"nut","kind":"nut_m24","start":"on_edge","seat":"hex_m24"}` | Seat the M24 nut in the hex pocket that matches its size. | FAIL FAILED: topple failed |
| hex_m24_flat_s100.mp4 | `{"part":"nut","kind":"nut_m24","start":"lying","seat":"hex_m24"}` | Seat the M24 nut in the hex pocket that matches its size. | OK, 86 steps |
| hex_m30_edge_s100.mp4 | `{"part":"nut","kind":"nut_m30","start":"on_edge","seat":"hex_m30"}` | Seat the M30 nut in the hex pocket that matches its size. | FAIL FAILED: place nut: no feasible release pose; place |
| hex_m30_flat_s100.mp4 | `{"part":"nut","kind":"nut_m30","start":"lying","seat":"hex_m30"}` | Seat the M30 nut in the hex pocket that matches its size. | OK, 81 steps |
| hex_m36_edge_s100.mp4 | `{"part":"nut","kind":"nut_m36","start":"on_edge","seat":"hex_m36"}` | Seat the M36 nut in the hex pocket that matches its size. | FAIL FAILED: place nut: no feasible release pose; place |
| hex_m36_flat_s100.mp4 | `{"part":"nut","kind":"nut_m36","start":"lying","seat":"hex_m36"}` | Seat the M36 nut in the hex pocket that matches its size. | OK, 83 steps |
| hole_m16_leaning_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"leaning","seat":"bore_m16"}` | Insert the M16x50 bolt into the hole that matches its size. | OK, 195 steps |
| hole_m16_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"lying","seat":"bore_m16"}` | Insert the M16x50 bolt into the hole that matches its size. | OK, 118 steps |
| hole_m16_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"standing","seat":"bore_m16"}` | Insert the M16x50 bolt into the hole that matches its size. | OK, 205 steps |
| hole_m24_leaning_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"leaning","seat":"bore_m24"}` | Insert the M24x70 bolt into the hole that matches its size. | OK, 193 steps |
| hole_m24_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"lying","seat":"bore_m24"}` | Insert the M24x70 bolt into the hole that matches its size. | OK, 129 steps |
| hole_m24_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"standing","seat":"bore_m24"}` | Insert the M24x70 bolt into the hole that matches its size. | OK, 219 steps |
| hole_m30_leaning_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"leaning","seat":"bore_m30"}` | Insert the M30x100 bolt into the hole that matches its size. | FAIL  |
| hole_m30_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"bore_m30"}` | Insert the M30x100 bolt into the hole that matches its size. | OK, 172 steps |
| hole_m30_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"standing","seat":"bore_m30"}` | Insert the M30x100 bolt into the hole that matches its size. | FAIL  |
| tray_m16_leaning_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"leaning","seat":"tray"}` | Pick up the M16x50 bolt and place it in the tray. | OK, 107 steps |
| tray_m16_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"lying","seat":"tray"}` | Pick up the M16x50 bolt and place it in the tray. | OK, 101 steps |
| tray_m16_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"standing","seat":"tray"}` | Pick up the M16x50 bolt and place it in the tray. | OK, 92 steps |
| tray_m24_leaning_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"leaning","seat":"tray"}` | Pick up the M24x70 bolt and place it in the tray. | OK, 105 steps |
| tray_m24_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"lying","seat":"tray"}` | Pick up the M24x70 bolt and place it in the tray. | OK, 95 steps |
| tray_m24_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"standing","seat":"tray"}` | Pick up the M24x70 bolt and place it in the tray. | OK, 93 steps |
| tray_m30_leaning_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"leaning","seat":"tray"}` | Pick up the M30x100 bolt and place it in the tray. | OK, 101 steps |
| tray_m30_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"tray"}` | Pick up the M30x100 bolt and place it in the tray. | OK, 97 steps |
| tray_m30_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"standing","seat":"tray"}` | Pick up the M30x100 bolt and place it in the tray. | FAIL  |
| tray_nut24_edge_s100.mp4 | `{"part":"nut","kind":"nut_m24","start":"on_edge","seat":"tray"}` | Pick up the M24 nut and place it in the tray. | OK, 94 steps |
| tray_nut24_flat_s100.mp4 | `{"part":"nut","kind":"nut_m24","start":"lying","seat":"tray"}` | Pick up the M24 nut and place it in the tray. | OK, 97 steps |
| tray_nut30_edge_s100.mp4 | `{"part":"nut","kind":"nut_m30","start":"on_edge","seat":"tray"}` | Pick up the M30 nut and place it in the tray. | OK, 94 steps |
| tray_nut30_flat_s100.mp4 | `{"part":"nut","kind":"nut_m30","start":"lying","seat":"tray"}` | Pick up the M30 nut and place it in the tray. | OK, 100 steps |
| tray_nut36_edge_s100.mp4 | `{"part":"nut","kind":"nut_m36","start":"on_edge","seat":"tray"}` | Pick up the M36 nut and place it in the tray. | OK, 94 steps |
| tray_nut36_flat_s100.mp4 | `{"part":"nut","kind":"nut_m36","start":"lying","seat":"tray"}` | Pick up the M36 nut and place it in the tray. | OK, 100 steps |
| tray_washer_s100.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"tray"}` | Pick up the M33 washer and place it in the tray. | OK, 76 steps |
| traystand_m16_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"lying","seat":"tray","pose":"standing"}` | Stand the M16x50 bolt on its head in the tray. | FAIL  |
| traystand_m16_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m16x50","start":"standing","seat":"tray","pose":"standing"}` | Stand the M16x50 bolt on its head in the tray. | OK, 95 steps |
| traystand_m24_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"lying","seat":"tray","pose":"standing"}` | Stand the M24x70 bolt on its head in the tray. | FAIL  |
| traystand_m24_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m24x70","start":"standing","seat":"tray","pose":"standing"}` | Stand the M24x70 bolt on its head in the tray. | OK, 99 steps |
| traystand_m30_lying_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"lying","seat":"tray","pose":"standing"}` | Stand the M30x100 bolt on its head in the tray. | FAIL  |
| traystand_m30_standing_s100.mp4 | `{"part":"bolt","kind":"bolt_m30x100","start":"standing","seat":"tray","pose":"standing"}` | Stand the M30x100 bolt on its head in the tray. | FAIL  |
| washer_bolt_s100.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","on":"bolt"} + bolt:bolt_m30x100:standing` | Slide the M33 washer onto the M30x100 bolt that is standing up. | OK, 135 steps |
| washer_hole_s100.mp4 | `{"part":"washer","kind":"washer_m33","start":"lying","seat":"bore_m30"}` | Place the M33 washer over the M30 hole. | OK, 75 steps |
