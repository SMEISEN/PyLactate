from __future__ import annotations

import numpy as np

from scipy.optimize import curve_fit


def _exponential_function(
    x: np.ndarray,
    a: float,
    b: float,
) -> np.ndarray:
    """
    Exponentialfunktion:

        y = a * exp(b * x)
    """
    return a * np.exp(b * x)


def exponential(
    x: np.ndarray,
    y: np.ndarray,
):
    """
    Erstellt ein exponentielles Fitmodell.

    Args:
        x:
            Laststufen.

        y:
            Laktatwerte.

    Returns:
        Callable Modell.
    """

    coefficients, _ = curve_fit(
        _exponential_function,
        x,
        y,
        p0=(
            max(float(np.min(y)), 0.1),
            0.01,
        ),
    )

    a, b = coefficients

    def model(
        values: np.ndarray,
    ) -> np.ndarray:
        return _exponential_function(
            np.asarray(values, dtype=float),
            a,
            b,
        )

    return model
