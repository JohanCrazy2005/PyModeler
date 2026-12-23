"""Tests for the edge-highlight shader path in ViewportWidget."""

import pytest

from pymodeler.render.viewport import ViewportWidget


def test_edge_highlight_shader_status_headless():
    vp = ViewportWidget()
    status = vp.get_edge_highlight_shader_status()
    assert status["shader_sources_ready"] is True
    assert "in_position" in status["vertex_shader"]
    assert "edge_color" in status["fragment_shader"]
    assert status["highlight_edges_enabled"] is False
    assert status["line_width"] == 1.0


def test_initialize_gl_does_not_crash_headless():
    vp = ViewportWidget()
    # Must not raise even without a display / GPU
    vp.initializeGL()
    status = vp.get_edge_highlight_shader_status()
    # compiled may be False in headless CI; sources remain ready
    assert status["shader_sources_ready"] is True


def test_paint_gl_respects_highlight_flag():
    vp = ViewportWidget()
    vp.set_highlight_edges(True)
    # paintGL is a no-op or early-return without a compiled program; must not raise
    vp.paintGL()
    summary = vp.get_line_batch_summary()
    assert summary["highlight_edges_enabled"] is True
