"""Match archived morphological features to a single dictionary path."""


def matches(o, model, restriction, tags):
    expected = {"V": "VERB", "VT": "VERB", "A": "ADJ"}.get(model, "NOUN")
    if o["direct"] != "True" or o["pos"] != expected:
        return False
    morph = set(o["morph"].split("|"))
    if restriction == "U" and "VerbForm=Fin" in morph and "Person=3" not in morph:
        return False
    if (
        "(numai) singular" in tags or "(la) singular" in tags or restriction == "S"
    ) and "Number=Sing" not in morph:
        return False
    if "(la) plural" in tags and "Number=Plur" not in morph:
        return False
    if "articulat" in tags and "Definite=Def" not in morph:
        return False
    if "feminin" in tags and "Gender=Fem" not in morph:
        return False
    if "neutru" in tags and model != "N":
        return False
    if model in ("N", "M", "F"):
        gender = (
            "Fem"
            if model == "F" or (model == "N" and "Number=Plur" in morph)
            else "Masc"
        )
        if "Gender=" + gender not in morph:
            return False
    return True
