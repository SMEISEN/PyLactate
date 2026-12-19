from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.thresholds.base import LT1Method


class LogLogMethod(LT1Method):
    """
    LT1-Bestimmung mittels Log-Log-Methode
    nach Beaver et al. (1985).

    Zwei lineare Regressionen werden im
    logarithmierten Belastungs-Laktat-Raum
    angepasst.

    Der optimale Teilungspunkt minimiert
    die gemeinsame Residuenquadratsumme.
    """

    name = "Log-Log (Beaver)"

    def __init__(
        self,
        min_points: int = 3,
    ) -> None:
        """
        Initialisiert die Log-Log-Methode.

        Args:
            min_points:
                Mindestanzahl der Messpunkte
                je Regressionssegment.

        Raises:
            ValueError:
                Wenn min_points kleiner als 2 ist.
        """
        super().__init__()

        if min_points < 2:
            raise ValueError(
                "min_points muss >= 2 sein."
            )

        self.min_points = min_points

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult:
        """
        Berechnet LT1 durch segmentierte
        lineare Regression im Log-Log-Raum.

        Args:
            context:
                Aktueller Analysekontext.

            fit_result:
                Fit-Ergebnis der Analyse.
                Wird für diese Methode nicht benötigt.

        Returns:
            ThresholdResult:
                Berechnete LT1 mit Belastung,
                Laktat und interpolierter Herzfrequenz.

        Raises:
            ValueError:
                Bei unzureichenden oder ungültigen
                Messwerten oder wenn kein gültiger
                Schnittpunkt bestimmt werden kann.
        """

        measurements = self.get_fit_measurements(
            context
        )

        measurements = sorted(
            measurements,
            key=lambda m: m.load,
        )

        x = np.array(
            [m.load for m in measurements],
            dtype=float,
        )

        y = np.array(
            [
                m.record.lactate_value
                for m in measurements
            ],
            dtype=float,
        )

        if len(x) < 2 * self.min_points:
            raise ValueError(
                "Nicht genügend Messwerte für "
                "die Log-Log-Methode."
            )

        if (
            not np.all(np.isfinite(x))
            or not np.all(np.isfinite(y))
        ):
            raise ValueError(
                "Messwerte müssen endlich sein."
            )

        if np.any(x <= 0) or np.any(y <= 0):
            raise ValueError(
                "Belastung und Laktat müssen "
                "größer als 0 sein."
            )

        if np.any(np.diff(x) <= 0):
            raise ValueError(
                "Belastungswerte müssen "
                "eindeutig und aufsteigend sein."
            )

        log_x = np.log(x)
        log_y = np.log(y)

        best_rss = np.inf
        best_load = None
        best_lactate = None

        n = len(x)

        for split in range(
            self.min_points,
            n - self.min_points + 1,
        ):

            x_left = log_x[:split]
            y_left = log_y[:split]

            x_right = log_x[split:]
            y_right = log_y[split:]

            slope_left, intercept_left = np.polyfit(
                x_left,
                y_left,
                1,
            )

            slope_right, intercept_right = np.polyfit(
                x_right,
                y_right,
                1,
            )

            # Ein LT1-Knick erfordert eine
            # zunehmende Steigung.
            if slope_right <= slope_left:
                continue

            predicted_left = (
                slope_left * x_left
                + intercept_left
            )

            predicted_right = (
                slope_right * x_right
                + intercept_right
            )

            rss = float(
                np.sum(
                    (y_left - predicted_left) ** 2
                )
                + np.sum(
                    (y_right - predicted_right) ** 2
                )
            )

            # Schnittpunkt der beiden Geraden
            # im logarithmierten Koordinatensystem.
            log_load = (
                intercept_left - intercept_right
            ) / (
                slope_right - slope_left
            )

            # Keine Extrapolation außerhalb
            # des gemessenen Belastungsbereichs.
            if not (
                log_x[0] <= log_load <= log_x[-1]
            ):
                continue

            log_lactate = (
                slope_left * log_load
                + intercept_left
            )

            load = float(np.exp(log_load))
            lactate = float(np.exp(log_lactate))

            if not (
                np.isfinite(load)
                and np.isfinite(lactate)
            ):
                continue

            if rss < best_rss:
                best_rss = rss
                best_load = load
                best_lactate = lactate

        if (
            best_load is None
            or best_lactate is None
        ):
            raise ValueError(
                "Kein gültiger LT1-Knickpunkt "
                "im Log-Log-Raum gefunden."
            )

        return self.create_result(
            context=context,
            load=best_load,
            lactate=best_lactate,
        )
