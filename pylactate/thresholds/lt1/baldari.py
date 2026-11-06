from __future__ import annotations

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.analysis.selector import MeasurementSelector
from pylactate.thresholds.base import LT1Method


class BaldariMethod(LT1Method):
    """
    Baldari LT1.

    Definiert LT1 als den ersten Belastungspunkt,
    an dem der Laktatanstieg gegenüber dem
    vorangehenden Messpunkt mindestens
    0.5 mmol/l beträgt.
    """

    name = "Baldari"

    def __init__(self):
        super().__init__()

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult:

        measurements = (
            MeasurementSelector()
            .get_fit_measurements(
                context.session
            )
        )

        measurements = sorted(
            measurements,
            key=lambda m: m.load,
        )

        if len(measurements) < 2:
            raise ValueError(
                "Mindestens zwei Messpunkte "
                "erforderlich."
            )

        for previous, current in zip(
            measurements[:-1],
            measurements[1:],
        ):
            delta = (
                current.record.lactate_value
                - previous.record.lactate_value
            )

            if delta >= 0.5:

                return self.create_result(
                    context=context,
                    load=current.load,
                    lactate=current.record.lactate_value,
                )

        raise ValueError(
            "Kein Baldari-Schwellenpunkt gefunden."
        )
