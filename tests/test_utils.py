from cadquery.utils import BiDict, multidispatch


def test_multimethod():
    class A:
        @multidispatch
        def f(self, a: int, c: str = "s"):
            return 1

        @multidispatch
        def f(self, a: int, b: int, c: str = "b"):
            return 2

    assert A().f(0, "s") == 1
    assert A().f(0, c="s") == 1
    assert A().f(0) == 1

    assert A().f(0, 1, c="s") == 2
    assert A().f(0, 1, "s") == 2
    assert A().f(0, 1) == 2

    assert A().f(a=0, c="s") == 1

    assert A().f(a=0, b=1, c="s") == 2

def test_bidict_reassignment():
    d = BiDict()
    d["s"] = "old"
    d["s"] = "new"
    assert dict(d) == {"s": "new"}
    assert d.inv == {"new": ["s"]}

    # reassigning the same value must not duplicate the inverse entry
    d["s"] = "new"
    assert d.inv == {"new": ["s"]}

    # one-many: moving one key keeps the other key's inverse entry
    d["t"] = "new"
    d["s"] = "other"
    assert d.inv == {"new": ["t"], "other": ["s"]}
