"""Authored paraphrases for the parser regression (writes tests/parser/paraphrases.json).

Each case names a scene from tasks.json, the phrasing, the expected engine goals (default: the scene task's goals),
whether the goal list is ordered, and the spec `ordered` flag it must produce. Distance-based expectations
('nearest the robot', 'farthest from the tray') are computed from the nominal scene geometry, not hand-guessed."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import SCENE, dets_of  # noqa: E402

T = json.load(open(os.path.join(HERE, "tasks.json")))["tasks"]
CASES = []

def G(part, seat=None, on=None, pose=None):
    return {k: v for k, v in dict(part=part, seat=seat, on=on, pose=pose).items() if v}

def add(task, text, goals=None, ordered=None, cats=(), swap=None):
    c = dict(task=task, text=text)
    if goals is not None: c["goals"] = goals
    if ordered is not None: c["ordered"] = ordered; c["task_ordered"] = ordered
    if cats: c["cats"] = list(cats)
    if swap is not None: c["swap"] = swap
    CASES.append(c)

def extreme(task, anchor, far=False, kind=None):
    a = {"tray": SCENE["tray_xy"], "robot": (0.0, 0.0)}[anchor]
    ds = [d for d in dets_of(T[task]["scene"]) if kind is None or d["kind"] == kind]
    key = lambda d: math.dist(d["xy"], a)
    return (max if far else min)(ds, key=key)["id"]

# --- before/after: hs3_g3_m16_then_m30 (small M16, big M30) ---------------------------------------------------
S2 = "hs3_g3_m16_then_m30"
SB = [G("small", "bore_m16"), G("big", "bore_m30")]; BS = SB[::-1]
for t in ["Insert the small bolt into its hole first, then the large bolt into its hole.",
          "Put the M16 bolt in its matching hole, then put the M30 bolt in its matching hole.",
          "Before inserting the larger bolt into its hole, insert the smaller bolt into its hole.",
          "Insert the larger bolt into its matching hole after inserting the smaller bolt into its matching hole.",
          "After the smaller bolt is in its hole, insert the larger bolt into its hole.",
          "Insert the larger bolt into its hole, but only after the smaller bolt is in its hole.",
          "Do not put the M30 bolt in its hole until the M16 bolt is in its hole.",
          "Don't insert the longer bolt into its matching hole before you have finished inserting the shorter bolt into its matching hole.",
          "Insert the bigger bolt into its hole, but not until you have inserted the smaller bolt into its hole.",
          "First insert the small bolt into its hole; afterwards insert the large bolt into its hole.",
          "Once the M16 bolt is in its hole, insert the M30 bolt into its hole.",
          "Insert the M16 bolt into its matching hole and then the M30 bolt into its matching hole.",
          "Never insert the larger bolt into its hole before the smaller bolt is in its hole.",
          "Insert the larger bolt into its matching hole only once the smaller bolt is in its matching hole.",
          "Seat the M16 bolt in its hole, followed by the M30 bolt in its hole.",
          "Start with the smaller bolt in its hole, then put the larger bolt in its hole.",
          "Last, insert the larger bolt into its hole. First, insert the smaller bolt into its hole.",
          "Insert the smaller bolt into its matching hole. Then insert the larger bolt into its matching hole.",
          "You must not insert the M30 bolt into its hole until you have finished inserting the M16 bolt into its hole.",
          "Make sure to insert the larger bolt into its matching hole, but not before the smaller bolt is in its matching hole."]:
    add(S2, t, SB, True, ["before_after"])
for t in ["Insert the M30 bolt into its hole first, then the M16 bolt into its hole.",
          "Do not insert the smaller bolt into its matching hole until you have finished inserting the larger bolt into its matching hole.",
          "You should insert the M16 bolt into its hole, but not before inserting the M30 bolt into its hole.",
          "Before you insert the small bolt into its hole, put the big bolt into its hole.",
          "Insert the shorter bolt into its hole after the longer bolt is in its hole.",
          "Insert the M16 bolt into its matching hole only after the M30 bolt is in its matching hole.",
          "Don't put the smaller bolt into its hole until the larger bolt is in its hole."]:
    add(S2, t, BS, True, ["before_after"])
for t in ["Insert both bolts into their matching holes.",
          "Insert the small bolt and the large bolt into their matching holes.",
          "Put each bolt in the hole that matches its size, in any order.",
          "Insert the M16 bolt into its hole and the M30 bolt into its hole.",
          "Seat the two bolts in their holes, in either order.",
          "Put the smaller bolt in its hole and put the larger bolt in its hole."]:
    add(S2, t, SB, False, ["before_after"])

# --- mixed order / negation: hs3_g4_m16_not_nut (small M16, nut M30, mid M24) ----------------------------------
S3 = "hs3_g4_m16_not_nut"
TR = [G("mid", "tray"), G("small", "bore_m16")]
for t in ["Put the larger bolt in the tray, then insert the smaller bolt into its matching hole.",
          "Do not insert the smaller bolt into its hole until the larger bolt is in the tray.",
          "Insert the smaller bolt into its hole, but not before putting the larger bolt in the tray.",
          "Insert the smaller bolt into its hole after you put the larger bolt in the tray."]:
    add(S3, t, TR, True, ["before_after"])
add(S3, "Put the nut in its hex pocket after putting the smaller bolt into its hole.", [G("small", "bore_m16"), G("nut", "hex_m30")], True, ["before_after"])
add(S3, "Do not put the nut in its pocket until you have finished inserting the smaller bolt into its hole.", [G("small", "bore_m16"), G("nut", "hex_m30")], True, ["before_after"])
add(S3, "Put the nut in the tray and the larger bolt in its hole.", [G("nut", "tray"), G("mid", "bore_m24")], False, ["before_after"])
for t in ["Insert the smaller bolt into its hole and leave the other bolt alone.",
          "Insert the smallest bolt into its matching hole; leave the other bolt.",
          "Insert the M16 bolt into its hole, not the M24 bolt.",
          "Insert the M16 bolt into its matching hole but not the M24.",
          "Insert the small bolt into its hole. Do not move the nut or the larger bolt.",
          "Insert the small bolt into its hole without touching the nut.",
          "Insert the M16 bolt into its hole; the nut and the M24 bolt stay where they are.",
          "Insert only the small bolt into its matching hole; ignore the rest.",
          "Only the small bolt moves: insert it into its matching hole.",
          "Insert the smaller bolt into its hole. The other bolt must not be moved.",
          "Insert the smaller bolt into its hole. Leave the nut and the larger bolt untouched.",
          "Insert the M16 bolt into its hole and don't touch anything else.",
          "Leave the larger bolt on the table and insert the smaller bolt into its hole.",
          "Do not insert the larger bolt; insert the smaller bolt into its hole.",
          "Insert the smaller bolt into its hole, not the larger one.",
          "Insert the smaller bolt into its hole. The nut should remain on the table.",
          "Ignore the nut and the larger bolt, and insert the smaller bolt into its hole."]:
    add(S3, t, [G("small", "bore_m16")], False, ["negation"])
# sizes, relative sizes, quantifiers, synonyms
for t, g in [("Put all the bolts in the tray.", [G("small", "tray"), G("mid", "tray")]),
             ("Put both bolts in the tray.", [G("small", "tray"), G("mid", "tray")]),
             ("Put every part in the tray.", [G("small", "tray"), G("mid", "tray"), G("nut", "tray")]),
             ("Put everything in the tray.", [G("small", "tray"), G("mid", "tray"), G("nut", "tray")]),
             ("Put all the parts into the bin.", [G("small", "tray"), G("mid", "tray"), G("nut", "tray")]),
             ("Move each bolt to the tray.", [G("small", "tray"), G("mid", "tray")]),
             ("Put the two bolts in the tray and the nut in its pocket.", [G("small", "tray"), G("mid", "tray"), G("nut", "hex_m30")]),
             ("Put the nut in the tray.", [G("nut", "tray")]),
             ("Put the M30 nut in the tray.", [G("nut", "tray")]),
             ("Put the larger bolt in the tray.", [G("mid", "tray")]),
             ("Put the longest bolt in the tray.", [G("mid", "tray")]),
             ("Put the M24 bolt in the tray.", [G("mid", "tray")]),
             ("Put the 70 mm bolt in the tray.", [G("mid", "tray")]),
             ("Put the shorter bolt in its hole.", [G("small", "bore_m16")]),
             ("Put the thinner bolt in its matching hole.", [G("small", "bore_m16")]),
             ("Insert the 50 mm bolt into the hole that matches its size.", [G("small", "bore_m16")]),
             ("Put the bigger bolt into the hole sized for it.", [G("mid", "bore_m24")]),
             ("Put the M24x70 bolt into its hole.", [G("mid", "bore_m24")]),
             ("Put the 16 mm bolt into its hole.", [G("small", "bore_m16")]),
             ("Put the hex nut into its recess.", [G("nut", "hex_m30")]),
             ("Put the nut in the container.", [G("nut", "tray")]),
             ("Drop the smaller bolt into the box.", [G("small", "tray")]),
             ("Put the larger bolt in the parts tray.", [G("mid", "tray")]),
             ("In the tray, put the larger bolt.", [G("mid", "tray")]),
             ("Into its matching hole, insert the smaller bolt.", [G("small", "bore_m16")]),
             ("Put the smaller screw in its hole.", [G("small", "bore_m16")]),
             ("Put the nut in its hexagonal pocket and the smaller bolt in the tray.", [G("nut", "hex_m30"), G("small", "tray")])]:
    add(S3, t, g, False)

# --- generic nouns / nearest-farthest: hs3_g6_tray_near_part (near washer, far M24 bolt, M30 nut) ----------------
S4 = "hs3_g6_tray_near_part"
for t in ["Put the part nearest the tray in the tray.",
          "Move the object closest to the tray into the tray.",
          "Place the piece that is nearest to the tray in the tray.",
          "Drop whichever item is closest to the tray into the tray.",
          "Take the thing nearest the tray and put it in the tray.",
          "Put the component closest to the tray into the bin.",
          "Move the part that sits closest to the tray into the tray.",
          "Pick up the object nearest to the tray and drop it in the tray.",
          "Put the nearest part to the tray in the tray.",
          "Put the washer in the tray."]:
    add(S4, t, [G("near", "tray")], False, ["generic_noun", "position"])
for t, anchor, far in [("Put the part farthest from the tray in the tray.", "tray", True),
                       ("Move the object that is farthest from the tray into the tray.", "tray", True),
                       ("Put the part closest to you in the tray.", "robot", False),
                       ("Put the part nearest the robot in the tray.", "robot", False),
                       ("Move the piece farthest from the robot into the tray.", "robot", True),
                       ("Put the object furthest from you into the tray.", "robot", True)]:
    add(S4, t, [G(extreme(S4, anchor, far), "tray")], False, ["generic_noun", "position"])
add(S4, "Move the bolt nearest the tray to the tray.", [G("far", "tray")], False, ["position"])

# --- nuts near/far: hs3_g6_tray_near_nut (near M36, far M24, bolt) -----------------------------------------------
S11 = "hs3_g6_tray_near_nut"
for t in ["Move the nut nearer the tray to the tray.",
          "Put whichever nut is closer to the tray in the tray.",
          "Place the nut that lies closest to the tray in the tray.",
          "Put the nearest nut to the tray in the tray.",
          "Put the nut closest to the tray in the bin and leave the other nut."]:
    add(S11, t, [G("near", "tray")], False, ["position"])
add(S11, "Put the nut farther from the tray in the tray.", [G("far", "tray")], False, ["position"])
add(S11, "Put the nut that is farthest from the tray into the tray.", [G("far", "tray")], False, ["position"])
add(S11, "Put the object nearest the tray in the tray.", [G(extreme(S11, "tray"), "tray")], False, ["generic_noun", "position"])
add(S11, "Put the nut nearer to you in the tray.", [G(extreme(S11, "robot", kind="nut"), "tray")], False, ["position"])
add(S11, "Put the bolt in the tray and leave the nuts.", [G("bolt", "tray")], False, ["negation"])
add(S11, "Put the nut nearer the tray into its pocket.", [G("near", "hex_m36")], False, ["position"])

# --- bolts near/far into holes: hs3_g6_hole_near_m24 (near M24, far M16) -----------------------------------------
S5 = "hs3_g6_hole_near_m24"
for t in ["Insert the bolt nearer the tray into its hole.",
          "Put whichever bolt is nearer to the tray into its matching hole.",
          "Seat the bolt closest to the tray in the hole that fits it.",
          "Insert the part nearest the tray into its hole.",
          "Place the screw nearer the tray in its hole.",
          "Insert the bolt nearer the tray into its hole and leave the other bolt."]:
    add(S5, t, [G("near", "bore_m24")], False, ["position"])
for t in ["Insert the bolt that lies farther from the tray into its matching hole.",
          "Insert the bolt farthest from the tray into the hole that matches its size."]:
    add(S5, t, [G("far", "bore_m16")], False, ["position"])
ids = {"near": "bore_m24", "far": "bore_m16"}
r = extreme(S5, "robot"); add(S5, "Put the bolt nearer the robot in its hole.", [G(r, ids[r])], False, ["position"])
r = extreme(S5, "robot", True); add(S5, "Insert the bolt further from you into its matching hole.", [G(r, ids[r])], False, ["position"])

# --- negation with three bolts: hs3_g4_m24_not_others (mid M24 goal; M16, M30 decoys) ------------------------------
S9 = "hs3_g4_m24_not_others"
for t in ["Insert the M24 bolt into its hole and leave the other bolts alone.",
          "Insert the middle bolt into its matching hole; the other two bolts stay on the table.",
          "Insert the middle-sized bolt into its hole, not the M30.",
          "Put the medium bolt in its hole. Do not move the smallest or the largest bolt.",
          "Insert the M24 bolt into its matching hole without moving the M16 and M30 bolts.",
          "Insert the bolt that is neither the largest nor the smallest into its hole.",
          "Put the second-largest bolt into its hole.",
          "Only the M24 bolt moves: insert it into its matching hole."]:
    add(S9, t, [G("mid", "bore_m24")], False, ["negation"])
for t, g in [("Put the largest bolt in the tray.", [G("big", "tray")]),
             ("Put the smallest bolt in its hole.", [G("small", "bore_m16")]),
             ("Put all three bolts into their holes.", [G("small", "bore_m16"), G("mid", "bore_m24"), G("big", "bore_m30")]),
             ("Insert every bolt into its matching hole.", [G("small", "bore_m16"), G("mid", "bore_m24"), G("big", "bore_m30")]),
             ("Put the largest and the smallest bolt in the tray.", [G("big", "tray"), G("small", "tray")]),
             ("Put the M30 bolt in the M30 hole and the M16 bolt in the tray.", [G("big", "bore_m30"), G("small", "tray")])]:
    add(S9, t, g, False)

# --- washer over a hole, bolt stays: hs3_g2_m24_bolt_stays ---------------------------------------------------------
S10 = "hs3_g2_m24_bolt_stays"
for t in ["Lay the washer over the M24 hole and leave the bolt where it is.",
          "Put the washer over the middle hole; do not move the bolt.",
          "Cover the M24 hole with the washer. The bolt stays on the table.",
          "Place the washer over the M24 hole, but not the bolt.",
          "Only the washer moves: put it over the M24 hole."]:
    add(S10, t, [G("washer", "bore_m24")], False, ["negation", "washer_stack"])

# --- hex pocket synonyms: hs3_h4_m24_m36_decoy30 (n24, n36 goals; n30 decoy) ---------------------------------------
S6 = "hs3_h4_m24_m36_decoy30"
for t in ["Put the smallest and the largest nut into their hexagonal pockets.",
          "Fit the M24 nut and the M36 nut into their matching hex recesses.",
          "Place the smallest nut and the largest nut in the hexagon-shaped pockets that match them.",
          "Seat the M24 and M36 nuts in their hex sockets.",
          "Put the smallest nut into its hexagonal recess and the largest nut into its hexagonal recess.",
          "Drop the M24 nut and the M36 nut into the hex cavities of the fixture.",
          "Place the smallest and largest nuts in the nut pockets that match their size.",
          "Put the M24 nut and the M36 nut in their pockets; leave the M30 nut alone.",
          "Fit the smallest and the largest nut into their hexagonal pockets, not the middle-sized nut.",
          "Insert the M24 nut into its matching hexagonal slot and the M36 nut into its matching hexagonal slot.",
          "Put the M24 nut in the M24 hexagonal pocket and the M36 nut in the M36 hexagonal pocket."]:
    add(S6, t, [G("n24", "hex_m24"), G("n36", "hex_m36")], False, ["seat_synonym"])
add(S6, "Put the M24 nut into the hexagonal pocket on the fixture that matches its size, then the M36 nut into its pocket.",
    [G("n24", "hex_m24"), G("n36", "hex_m36")], True, ["seat_synonym", "before_after"])

# --- bolt + nut to fixture (public scene; size phrasings are swap-invariant) ---------------------------------------
S1 = "bolt_and_nut_to_fixture"
for t in ["Put the nut in its hex pocket and the small bolt in its hole.",
          "Insert the M16 bolt into its bore and set the M30 nut into its hexagonal recess.",
          "Place the smaller bolt in its matching hole and the nut in its matching hexagonal pocket.",
          "Seat the nut in the hexagonal pocket that fits it and the smaller bolt in the hole that fits it.",
          "Put the nut in the M30 pocket and the M16 bolt in the M16 hole.",
          "Insert the 16 mm bolt into its hole and the 30 mm nut into its pocket.",
          "The nut goes into its pocket and the smaller bolt goes into its hole.",
          "Insert the shorter bolt into its hole and seat the nut in its hexagonal pocket."]:
    add(S1, t, None, False, ["seat_synonym"])

# --- standing pose: hs3_h1_m24_mixed (one M24 bolt) ----------------------------------------------------------------
S7 = "hs3_h1_m24_mixed"
for t in ["Move the bolt to the tray and leave it standing upright.",
          "Stand the bolt on its head in the tray.",
          "Put the bolt in the tray standing upright.",
          "Place the bolt upright in the tray.",
          "Put the bolt in the tray so that it stands on its head.",
          "Place the bolt in the tray head down.",
          "Put the bolt in the tray, standing on its head.",
          "Stand the bolt up in the tray.",
          "Place the bolt vertically in the tray.",
          "Move the bolt into the tray and stand it on its head.",
          "Put the bolt into the bin, upright.",
          "Set the bolt in the tray with its head down.",
          "Place the bolt in the tray and leave it standing.",
          "Leave the bolt standing upright in the tray.",
          "Put the bolt in the tray standing on its head."]:
    add(S7, t, [G("bolt", "tray", pose="standing")], False, ["standing_pose"])
for t in ["Put the bolt in the tray.", "Lay the bolt flat in the tray.", "Drop the bolt into the tray and leave it there."]:
    add(S7, t, [G("bolt", "tray")], False, ["standing_pose"])

# --- washer on a bolt: hs3_h3_two_larger (b24, b30 standing; washer) -----------------------------------------------
S8 = "hs3_h3_two_larger"
for t in ["Put the washer on the taller bolt.",
          "Slide the washer over the larger standing bolt.",
          "Drop the washer over the shank of the M30 bolt.",
          "Thread the washer onto the longer of the two upright bolts.",
          "Place the washer onto the bigger bolt, not the M24.",
          "Put the washer over the tallest bolt.",
          "Put the ring on the taller bolt."]:
    add(S8, t, [G("washer", on="b30")], False, ["washer_stack"])
for t in ["Put the washer on the shorter bolt.", "Slide the washer down the shaft of the M24 bolt."]:
    add(S8, t, [G("washer", on="b24")], False, ["washer_stack"])

# --- goals phrased with exclusion words ('stays', 'remain', 'without', 'never', 'leave'): the goal must survive ----
for task, t, g in [
        ("hs3_g2_m24_bolt_stays", "Place the washer over the M24 hole so that it stays flat and centred.", [G("washer", "bore_m24")]),
        ("hs3_g2_m24_bolt_stays", "Lay the washer over the M24 hole and make sure it stays centred.", [G("washer", "bore_m24")]),
        ("hs3_g2_m24_bolt_stays", "The washer must end up over the M24 hole; the bolt must stay where it is.", [G("washer", "bore_m24")]),
        ("hs3_h3_two_larger", "The M30 bolt must remain standing; put the washer on it.", [G("washer", on="b30")]),
        ("hs3_h3_two_larger", "The taller bolt should stay upright: slide the washer over it.", [G("washer", on="b30")]),
        ("hs3_h3_two_larger", "Put the washer on the M30 bolt; the M24 bolt should remain where it is.", [G("washer", on="b30")]),
        ("hs3_h3_two_larger", "Do not move the M24 bolt; put the washer on the M30 bolt.", [G("washer", on="b30")]),
        ("hs3_g6_tray_near_part", "Seat the nut in its pocket without moving the bolt.", [G("nut", "hex_m30")]),
        ("hs3_g6_tray_near_part", "Insert the bolt into its hole, then leave the nut where it is.", [G("far", "bore_m24")]),
        ("hs3_g6_tray_near_part", "Insert the bolt into its hole without touching the washer or the nut.", [G("far", "bore_m24")]),
        ("hs3_g6_tray_near_part", "Don't put the bolt in the tray; put it in its hole.", [G("far", "bore_m24")]),
        ("hs3_g6_tray_near_part", "The washer must stay on the table; put the nut in its pocket and the bolt in its hole.", [G("nut", "hex_m30"), G("far", "bore_m24")]),
        ("hs3_h1_m24_mixed", "Put the bolt in the tray and make sure it stays there.", [G("bolt", "tray")]),
        ("hs3_h1_m24_mixed", "Put the bolt in the tray so that it remains upright.", [G("bolt", "tray", pose="standing")]),
        ("hs3_h1_m24_mixed", "Do not drop the bolt; put it in the tray.", [G("bolt", "tray")]),
        ("hs3_h1_m24_mixed", "Put the bolt in the tray and make sure it stays standing on its head.", [G("bolt", "tray", pose="standing")]),
        ("wob_m24_w33", "Never drop the washer: carry it over the bolt and slide it down.", [G("washer", on="bolt")]),
        ("wob_m24_w33", "Never drop the washer; carry it over the bolt and slide it down.", [G("washer", on="bolt")]),
        ("wob_m24_w33", "The bolt must remain standing while you slide the washer onto it.", [G("washer", on="bolt")]),
        ("hs3_g4_m16_not_nut", "Insert the smaller bolt into its hole without moving the nut.", [G("small", "bore_m16")]),
        ("hs3_g4_m16_not_nut", "Put the nut in its pocket; it must stay flat.", [G("nut", "hex_m30")]),
        ("hs3_g4_m24_not_others", "Insert the M24 bolt into its hole, then leave the other bolts where they are.", [G("mid", "bore_m24")])]:
    add(task, t, g, False, ["negation", "exclusion_words"])

json.dump(CASES, open(os.path.join(HERE, "paraphrases.json"), "w"), indent=1)
print(len(CASES), "paraphrases")
