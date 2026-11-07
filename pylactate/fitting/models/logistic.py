from __future__ import annotations

import numpy as np

from scipy.optimize import curve_fit


def _logistic_function(
    x: np.ndarray,
    a: float,
    b: float,
    c: float,
    d: float,
) -> np.ndarray:
    """
    4-Parameter-Logistik:

        y = d + a / (1 + exp(-b * (x - c)))

    a:
        Kurvenhöhe

    b:
        Steigung

    c:
        Wendepunkt

    d:
        Offset
    """
    return d + (
        a
        / (
            1.0
            + np.exp(
                -b * (x - c)
            )
        )
    )


def logistic(
    x: np.ndarray,
    y: np.ndarray,
):
    """
    Erstellt ein logistisches Fitmodell.

    Args:
        x:
            Laststufen.

        y:
            Laktatwerte.

    Returns:
        Callable Modell.
    """

    a0 = float(
        np.max(y) - np.min(y)
    )

    b0 = 0.05

    c0 = float(
        np.median(x)
    )

    d0 = float(
        np.min(y)
    )

    coefficients, _ = curve_fit(
        _logistic_function,
        x,
        y,
        p0=(
            max(a0, 0.1),
            b0,
            c0,
            d0,
        ),
        maxfev=20000,
    )

    a, b, c, d = coefficients

    def model(
        values: np.ndarray,
    ) -> np.ndarray:
        return _logistic_function(
            np.asarray(
                values,
                dtype=float,
            ),
            a,
            b,
            c,
            d,
        )

    return model
