# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Fakturafalter-Mitwirkende
"""rc6: Im Schritt „Spalten je Block“ und in der Anfangsregel hat nur der Kasten einen Rahmen, nicht jede Textzeile
darin (Stilregel über objectName statt ``QFrame { … }``). Fiktive Daten."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from .test_gui import qapp  # noqa: F401 – Fixture
from .test_rc3_gui_steuerpflicht import _spalten_je_block


def _kein_rahmen_an_labels(qapp, kasten, hintergrund: str) -> None:
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QLabel

    kasten.resize(420, 320)
    kasten.show()
    qapp.processEvents()
    labels = [lb for lb in kasten.findChildren(QLabel) if lb.isVisible() and lb.width() > 20 and lb.height() > 8]
    assert labels
    bild = kasten.grab().toImage()
    for lb in labels:
        p = lb.mapTo(kasten, lb.rect().topLeft())
        links = QColor(bild.pixel(p.x(), p.y() + lb.height() // 2)).name()
        assert links == hintergrund, (lb.text()[:30], links)


@pytest.mark.parametrize("hell", [False, True])
def test_spalten_je_block_kaesten_nur_aussen_gerahmt(qapp, hell):
    s = _spalten_je_block(qapp, "steuerblock_ust")
    s.set_hell(hell)
    s._karten()
    for kasten in (s.box_spalte, s.box_pflicht):
        assert "#" in kasten.styleSheet().split("{")[0]
        assert kasten.objectName()
    s.close()


@pytest.mark.parametrize("hell", [False, True])
def test_anfangsbox_labels_ohne_eigenen_rahmen(qapp, hell):
    from fakturafalter.gui.blockassistent import AnfangsBox

    b = AnfangsBox()
    b.set_hell(hell)
    b.zeigen({"typ": "kopf", "start": 1, "anfang": [{"art": "zeile", "wert": 1}], "daten": [(2, ["K", "RE-1"])]})
    assert b.styleSheet().lstrip().startswith("QFrame#anfangsbox")
    _kein_rahmen_an_labels(qapp, b, "#ffffff" if hell else "#1a202c")
    b.close()
