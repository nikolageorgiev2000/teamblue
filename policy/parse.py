"""Instruction parser (drop-in for the bundled regex parse.py).

parse(text)            -> goal spec in the rcparse schema (policy/rcparse/schema.py): kind/size/rank/pos/state refs
resolve(spec, dets, scene[, seat_scores]) -> engine Goals with concrete part/seat names (+ decoys, ordering, status)
parse_legacy(text)     -> the old parse.py dict format (used by classical.py)
"""
from .rcparse.api import parse, resolve, parse_legacy, Goal  # noqa: F401
