from grammar import risks


def test_local_auxiliary():
    for text in ["m-am ", "le‑a ", "au ", "s-a mai "]:
        assert risks(text, "", True) == (True, False)
    assert risks("usturoi ", "", True) == (False, False)
    assert risks("", "VerbForm=Part", False) == (True, False)


def test_supine_requires_participle():
    for text in ["sala de ", "bune de ", "la ", "pentru "]:
        assert risks(text, "", True) == (False, True)
        assert risks(text, "", False) == (False, False)
    assert risks("verde ", "", True) == (False, False)
