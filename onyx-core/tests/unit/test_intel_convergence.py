import pytest

from onyx_core.intel import convergence as cv

P = {
    "A": {
        "T1059.001",
        "T1566.001",
        "T1105",
        "T1027",
        "T1600",
        "T1601",
        "T1602",
        "T1603",
        "T1604",
        "T1605",
    },
    "B": {
        "T1059.001",
        "T1566.001",
        "T1105",
        "T1027",
        "T1700",
        "T1701",
        "T1702",
        "T1703",
        "T1704",
        "T1705",
    },
    "C": {
        "T1059.001",
        "T1566.001",
        "T1105",
        "T1027",
        "T1600",
        "T1601",
        "T1602",
        "T1801",
        "T1802",
        "T1803",
    },
    "D": {"T1059.001", "T1566.001", "T1105"},
}


def test_idf_downweights_ubiquitous_techniques():
    w = cv.idf_weights(P)
    assert w["T1059.001"] < w["T1600"] < w["T1700"]
    ab = cv.compare("A", "B", P)
    ac = cv.compare("A", "C", P)
    # A-B share only ubiquitous techniques; A-C share rare ones.
    assert ab.weighted < ab.jaccard
    assert ac.weighted > ab.weighted
    assert "T1600" in ac.distinctive_shared and "T1059.001" not in ac.distinctive_shared
    assert "not attribution" in ab.caveat


def test_small_profile_warning_and_levels():
    r = cv.compare("A", "D", P)
    assert any("only 3" in x for x in r.warnings)
    assert cv.normalise(["t1059.001", " T1059.003 ", ""], "parent") == {"T1059"}
    assert cv.jaccard(set(), {"x"}) == 0.0
    assert cv.weighted_jaccard(set(), {"x"}, {}) == 0.0
    with pytest.raises(KeyError):
        cv.compare("A", "Z", P)


def test_matrix_symmetric_and_nearest():
    m = cv.matrix(P)
    assert m["A"]["A"] == 1.0
    assert all(m[x][y] == m[y][x] for x in P for y in P)
    plain = cv.matrix(P, weighted=False)
    assert plain["A"]["B"] == cv.compare("A", "B", P).jaccard
    top = cv.nearest("A", P, top=2)
    assert top[0].b == "C" and len(top) == 2
