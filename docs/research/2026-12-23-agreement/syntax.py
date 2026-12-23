"""Conservative positive evidence at the target, independent of ratings."""


def agreement(target, head):
    for feature in ("Gender", "Number"):
        a, b = target.morph.get(feature), head.morph.get(feature)
        if a and b and not set(a).intersection(b):
            return "conflict"
    return (
        "agree"
        if all(t.morph.get(k) for t in (target, head) for k in ("Gender", "Number"))
        else "unknown"
    )


def assess(t, verbal_form):
    before = t.doc[: t.i]
    after = t.doc[t.i + 1 :]
    comma = bool(before and after and before[-1].text == after[0].text == ",")
    serial = comma or (t.dep_ == "conj" and bool(before) and before[-1].text == ",")
    coordinated = t.dep_ == "conj" or any(c.dep_ == "cc" for c in t.children)
    relation = "unknown"
    status = "unknown"
    head = None
    if t.pos_ == "ADJ":
        if t.dep_ == "amod" and t.head.pos_ in ("NOUN", "PROPN"):
            head = t.head
            relation = "modifier"
        elif any(c.dep_ == "cop" for c in t.children):
            subjects = [c for c in t.children if c.dep_ == "nsubj" and c.pos_ == "NOUN"]
            if len(subjects) == 1:
                head = subjects[0]
                relation = "predicate"
        if head is not None:
            status = agreement(t, head)
    elif t.pos_ == "NOUN":
        relation = "verbal_noun" if verbal_form else "noun"
        det = [c for c in t.children if c.dep_ == "det"]
        if any(agreement(t, d) == "conflict" for d in det):
            status = "conflict"
        elif t.dep_ in {"obj", "nsubj", "obl", "nmod", "iobj", "appos"}:
            status = "nominal"
    return dict(
        dependency=t.dep_,
        head_pos=t.head.pos_,
        relation=relation,
        agreement=status,
        serial=int(serial),
        coordinated=int(coordinated),
    )


def retain(r, rule):
    if (
        r["excluded"]
        or not r["candidates"]
        or r["part"] == "1"
        or r["supine_risk"] == "1"
        or r["prose"] == "0"
    ):
        return False
    if rule == "prose":
        return True
    if r["serial"] or r["agreement"] == "conflict":
        return False
    if rule == "screen":
        return True
    if r["coordinated"]:
        return False
    if rule == "uncoordinated":
        return True
    return r["agreement"] in ("agree", "nominal")
