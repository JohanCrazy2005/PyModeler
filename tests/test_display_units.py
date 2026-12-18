"""Tests for display unit helpers."""

from unittest.mock import patch, MagicMock
from pymodeler.core.display_units import (
    get_display_unit,
    set_display_unit,
    to_display,
    from_display,
    unit_suffix,
    MM_PER_IN,
)


def test_default_is_mm():
    with patch("pymodeler.core.display_units.QSettings") as mock_qs:
        mock_qs.return_value.value.return_value = "mm"
        assert get_display_unit() == "mm"
        assert to_display(25.4) == 25.4
        assert from_display(25.4) == 25.4
        assert unit_suffix() == " mm"


def test_inches_conversion():
    with patch("pymodeler.core.display_units.QSettings") as mock_qs:
        mock_qs.return_value.value.return_value = "in"
        assert get_display_unit() == "in"
        assert abs(to_display(25.4) - 1.0) < 1e-6
        assert abs(from_display(1.0) - 25.4) < 1e-6
        assert unit_suffix() == " in"
        assert abs(to_display(50.8) - 2.0) < 1e-6


def test_roundtrip():
    with patch("pymodeler.core.display_units.QSettings") as mock_qs:
        mock_qs.return_value.value.return_value = "in"
        original = 18.0
        disp = to_display(original)
        back = from_display(disp)
        assert abs(back - original) < 1e-6


def test_set_display_unit_persists_and_normalizes():
    mock_settings = MagicMock()
    with patch("pymodeler.core.display_units.QSettings", return_value=mock_settings):
        assert set_display_unit("in") == "in"
        mock_settings.setValue.assert_called_with("display_unit", "in")

        mock_settings.reset_mock()
        assert set_display_unit("mm") == "mm"
        mock_settings.setValue.assert_called_with("display_unit", "mm")

        mock_settings.reset_mock()
        assert set_display_unit("bogus") == "mm"
        mock_settings.setValue.assert_called_with("display_unit", "mm")
