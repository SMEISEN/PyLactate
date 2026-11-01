from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator


def pchip(
    x: np.ndarray,
    y: np.ndarray,
) -> PchipInterpolator:
    """
    Erstellt einen PCHIP-Interpolator.

    Eigenschaften:

    - formtreu
    - monotonitätserhaltend
    - keine Overshoots
    - gut geeignet für Laktatkurven

    Args:
        x:
            Stützstellen.

        y:
            Messwerte.

    Returns:
        Konfiguriertes PCHIP-Modell.
    """

    return PchipInterpolator(
        x,
        y,
        extrapolate=True,
    )
