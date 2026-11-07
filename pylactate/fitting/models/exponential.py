from __future__ import annotations

import numpy as np

from scipy.optimize import curve_fit


def _exponential_function(
    x: np.ndarray,
    a: float,
    b: float,
    c: float,
) -> np.ndarray:
    return a * np.exp(b * x) + c


def exponential(
    x: np.ndarray,
    y: np.ndarray,
    use_offset: bool = True,
    fixed_offset: float | None = None,
):
    """
    Erstellt ein exponentielles Fitmodell.

    Varianten:

        use_offset=False
            y = a * exp(b * x)

        use_offset=True
            y = a * exp(b * x) + c

        fixed_offset=<wert>
            y = a * exp(b * x) + fixed_offset

    Args:
        x:
            Laststufen.

        y:
            Laktatwerte.

        use_offset:
            Offsetparameter c mitfitten.

        fixed_offset:
            Fester Offsetwert.

    Returns:
        Callable Modell.
    """

    if fixed_offset is not None:

        def model_function(
            x_values: np.ndarray,
            a: float,
            b: float,
        ) -> np.ndarray:
            return (
                a * np.exp(b * x_values)
                + fixed_offset
            )

        coefficients, _ = curve_fit(
            model_function,
            x,
            y,
            p0=(
                max(float(np.max(y) - fixed_offset), 0.1),
                0.01,
            ),
            maxfev=10000,
        )

        a, b = coefficients

        def model(
            values: np.ndarray,
        ) -> np.ndarray:
            return model_function(
                np.asarray(values, dtype=float),
                a,
                b,
            )

        return model

    if use_offset:

        coefficients, _ = curve_fit(
            _exponential_function,
            x,
            y,
            p0=(
                max(float(np.max(y) - np.min(y)), 0.1),
                0.01,
                float(np.min(y)),
            ),
            maxfev=10000,
        )

        a, b, c = coefficients

        def model(
            values: np.ndarray,
        ) -> np.ndarray:
            return _exponential_function(
                np.asarray(values, dtype=float),
                a,
                b,
                c,
            )

        return model

    def no_offset_function(
        x_values: np.ndarray,
        a: float,
        b: float,
    ) -> np.ndarray:
        return a * np.exp(b * x_values)

    coefficients, _ = curve_fit(
        no_offset_function,
        x,
        y,
        p0=(
            max(float(np.min(y)), 0.1),
            0.01,
        ),
        maxfev=10000,
    )

    a, b = coefficients

    def model(
        values: np.ndarray,
    ) -> np.ndarray:
        return no_offset_function(
            np.asarray(values, dtype=float),
            a,
            b,
        )

    return model
