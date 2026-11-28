# policy.perception

Learned sim perception (Option C net) behind the `World` interface rcskills consumes. Works from the obs
envelope only: wrist/left/right JPEGs plus `proprio.joint_pos`. The wrist camera comes from FK of the measured
joints (exact); the side cameras start from nominal `cell.json` and are refined jointly with the fixture.

```python
from policy.perception import NetPerception
P = NetPerception()                      # loads $RC_WEIGHTS_DIR/perception/net.pt (default /weights); cuda if available
W = P.observe(obs)                       # one frame; fixture is median-fused over all frames since reset()
W.fixture(); W.seats(); W.part_pose("bolt_m24x70")   # -> FixturePose, seats_for(...), (pos (3,), R (3,3))
W.parts                                  # [{part_id, pos, R, yaw, state, seat, score}]
W = P.observe_many([obs_a, obs_b, obs_c])  # several wrist poses (+ side views): fused poses,
W.parts[i]["conf"], W.parts[i]["occluded"], W.fixture_info, W.occluded()  # per-object confidence / occlusion
P.read_goal(obs)                         # goal wrist image (arm at HOME) -> {"seats": [...], "moved": [...]}
P.refine(obs, seat_id)                   # close wrist view -> {"xy", "yaw"} of that seat
P.reset()                                # new episode
```

Part ids: `bolt_m16x50 bolt_m24x70 bolt_m30x100`, nuts `nut_m12..nut_m36`, washers `washer_m12..washer_m33`
(`kpdefs.PART_IDS`); states: bolts `lying leaning standing head_up`, nuts/washers `flat on_edge` (`infer.py`). Map task part names with
`NetPerception(aliases={"large_bolt": "bolt_m30x100", ...})`.

Weights: `perception/net.pt` (99 MB) in the HF weights repo. Never commit it here.
Accuracy and runtime: see `ACCURACY.md`.

## v5 additions

- `SURVEY_Q` (`world.py`): five safety-checked joint poses (rad), ranked. Visit the first 3, then
  `observe_many([...])`. If `World.occluded()` is non-empty, also visit 4 and 5.
- `fuse_frames` drops parts seen in fewer than `MIN_SUPPORT` (1/3) of the views that cover them. This keeps false
  positives near 0.1 per episode up to 16 views.
- `verify_goal(goal, world=None)`: `goal` is the output of `read_goal`. Returns
  `{ok, seats: {seat: part_id|None}, missing}`, for the retry loop.
- `refine(obs, seat_id)` for bores now takes the seat from the wrist-only fixture fit, which stays within about 1 mm
  with a held bolt or washer in view. Accuracy is in `ACCURACY.md`.
- v5 net: upload `net_kitft2.pt` as `perception/net.pt` in the weights repo. It takes a 4th input channel (log ray
  distance to the table, `kpdefs.geom_channel`, from camera K + pose) and has an instance-identity head;
  `infer.load_net` detects the checkpoint type, so the v4 `net.pt` still loads.
