from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.thresholds.base import LT1Method


class MinimumLactateEquivalentMethod(LT1Method):
    """
    Aerobe Schwelle nach dem Minimum
    des Laktatäquivalents.

    Definition:

        LT1 = min(Laktat / Belastung)
    """

    name = "Dickhuth LT1"

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult:
        """
        Bestimmt LT1 anhand des minimalen
        Laktatäquivalents der Messpunkte.

        Args:
            context: Aktueller Analysekontext.
            fit_result: Fit-Ergebnis, hier ungenutzt.

        Returns:
            ThresholdResult mit LT1.

        Raises:
            ValueError: Bei fehlenden oder
                ungültigen Messwerten.
        """

        measurements = self.get_fit_measurements(
            context
        )

        if not measurements:
            raise ValueError(
                "Keine Messwerte vorhanden."
            )

        loads = np.array(
            [m.load for m in measurements],
            dtype=float,
        )

        lactates = np.array(
            [
                m.record.lactate_value
                for m in measurements
            ],
            dtype=float,
        )

        if (
            not np.all(np.isfinite(loads))
            or not np.all(np.isfinite(lactates))
            or np.any(loads <= 0)
            or np.any(lactates < 0)
        ):
            raise ValueError(
                "Ungültige Belastungs- oder "
                "Laktatwerte."
            )

        equivalents = lactates / loads

        idx = int(
            np.argmin(equivalents)
        )

        return self.create_result(
            context=context,
            load=float(loads[idx]),
            lactate=float(lactates[idx]),
        )
