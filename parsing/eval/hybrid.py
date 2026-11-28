"""Hybrids of the rule grammar and a constrained LLM, gated by validate.errors."""
import rules, validate
from schema import canonical, key

def make(llm_parse, mode="rules_first"):
    def parse(text):
        r = rules.parse(text); r_ok = not validate.errors(r)
        if mode == "rules_first" and r_ok:
            return r
        l = llm_parse(text)
        l = canonical(l) if l else None
        l_ok = l is not None and not validate.errors(l)
        if mode == "llm_first":
            return l if l_ok else r
        if mode == "rules_first":
            return l if l_ok else r
        if mode == "agree":  # both run; on disagreement prefer the valid one, then rules (flagged low confidence)
            if l_ok and not r_ok: return l
            return r
    return parse
