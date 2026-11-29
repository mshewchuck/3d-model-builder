import itertools

import pytest
from manifold3d import JoinType, Manifold, OpType

from modelbuilder.templates import PanelMagnetTemplate
from modelbuilder.templates.panel_magnet import _reading


@pytest.fixture(scope="module")
def tmpl():
    return PanelMagnetTemplate()


@pytest.fixture(scope="module")
def result(tmpl):
    return tmpl.build(tmpl.defaults())


def test_parts_do_not_overlap_and_hold_together(result):
    assert [p.name.split(" - ")[0] for p in result.print_parts] == ["Blue", "White", "Blue", "Green"]
    for a, b in itertools.combinations(result.print_parts, 2):
        assert (a.solid ^ b.solid).volume() == pytest.approx(0, abs=1e-3)
    whole = Manifold.batch_boolean([p.solid for p in result.print_parts], OpType.Add)
    assert len(whole.decompose()) == 1


def test_square_size_and_layers(tmpl, result):
    v = tmpl.defaults()
    b = result.assembled[0].solid.bounding_box()
    assert b[3] - b[0] == pytest.approx(v["size"] * 0.96, abs=0.1) == pytest.approx(b[4] - b[1], abs=0.1)
    assert result.assembled[1].solid.bounding_box()[5] == pytest.approx(b[5])  # white is flush
    for p in result.assembled[2:]:
        assert p.solid.bounding_box()[5] == pytest.approx(b[5] + v["raised"])


def test_details_print_with_a_04_nozzle(tmpl):
    v = tmpl.defaults()
    k = v["size"] / 200
    _, _, blue, green = tmpl.artwork(v)
    for cs in (blue, green):
        cs = cs.scale([k, k])
        kept = cs.offset(-0.3, JoinType.Round).offset(0.3, JoinType.Round)
        # the pointed tips of the display segments round off slightly; nothing else may shrink
        assert kept.area() > 0.96 * cs.area()
        assert len(kept.decompose()) == len(cs.decompose())  # no stroke or dot is lost


def test_digits_are_separate_segments(tmpl):
    _, _, blue, _ = tmpl.artwork(tmpl.defaults() | {"volts": 888.8, "amps": 888.8, "kilowatts": 888.8, "load": 10})
    # 12 digits x 7 segments + 3 decimal points, plus the logo (4 pieces) and 6 button-letter pieces
    assert len(blue.decompose()) >= 12 * 7 + 3


def test_reading_format():
    assert _reading(480) == "480.0" and _reading(5.05) == "5.050" and _reading(60) == "60.00"
    assert _reading(12345) == "9999"


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_magnet_pockets(tmpl, n):
    v = tmpl.defaults() | {"magnet_count": n}
    body = tmpl.build(v).assembled[0].solid
    slab = Manifold.cube([v["size"] - 12, v["size"] - 12, v["magnet_t"]], center=True).translate([0, 0, v["magnet_t"] / 2])
    assert len((slab - body).decompose()) == n
