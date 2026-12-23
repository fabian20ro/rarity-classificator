from types import SimpleNamespace

from syntax import assess


def token(pos, dep, gender, number):
    return SimpleNamespace(
        pos_=pos,
        dep_=dep,
        morph={"Gender": [gender], "Number": [number]},
        doc=[],
        i=0,
        children=[],
    )


def test_gender_number_and_missing_features():
    adj = token("ADJ", "amod", "Masc", "Sing")
    adj.head = token("NOUN", "obj", "Masc", "Sing")
    assert assess(adj, True)["agreement"] == "agree"
    adj.head.morph["Gender"] = ["Fem"]
    assert assess(adj, True)["agreement"] == "conflict"
    adj.head.morph = {"Number": ["Plur"]}
    assert assess(adj, True)["agreement"] == "conflict"
    adj.head.morph = {"Number": ["Sing"]}
    assert assess(adj, True)["agreement"] == "unknown"


def test_nominal_use_requires_compatible_determiner():
    noun = token("NOUN", "obj", "Masc", "Sing")
    noun.head = token("VERB", "ROOT", "Masc", "Sing")
    assert assess(noun, True)["relation"] == "verbal_noun"
    assert assess(noun, True)["agreement"] == "nominal"
    noun.children = [token("DET", "det", "Fem", "Sing")]
    assert assess(noun, True)["agreement"] == "conflict"


def test_coordination_is_separate_from_comma_list():
    target = token("NOUN", "conj", "Fem", "Sing")
    target.head = target
    target.i = 1
    target.doc = [SimpleNamespace(text="sau"), target]
    assert assess(target, False)["coordinated"] == 1
    assert assess(target, False)["serial"] == 0
    target.doc[0].text = ","
    assert assess(target, False)["serial"] == 1
