from __future__ import annotations
from abc import ABC, abstractmethod

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.analysis.selector import MeasurementSelector
from pylactate.model.enums import ThresholdType
from pylactate.model.session import MeasurementReview


class ThresholdMethod(ABC):

    threshold_type: ThresholdType

    def __init__(self):
        self.selector = MeasurementSelector()

    def get_fit_measurements(
        self,
        context: AnalysisContext,
    ) -> list[MeasurementReview]:
        """
        Liefert die für den Fit zulässigen Messpunkte.
        """

        return self.selector.get_fit_measurements(
            context.session
        )

    def create_result(
        self,
        context: AnalysisContext,
        load: float,
        lactate: float,
    ) -> ThresholdResult:
        load_unit = (
            context.session
            .measurements[0]
            .load_unit
        )
        return ThresholdResult(
            method_name=self.name,
            threshold_type=self.threshold_type,
            load=load,
            load_unit=load_unit,
            lactate=lactate,
            heart_rate=self.interpolate_heart_rate(
                context=context,
                load=load,
            ),
        )

    def interpolate_heart_rate(
        self,
        context: AnalysisContext,
        load: float,
    ) -> float | None:
        """
        Interpoliert die Herzfrequenz anhand der
        umliegenden Messpunkte.
        """

        measurements = sorted(
            self.get_fit_measurements(context),
            key=lambda m: m.load,
        )

        if not measurements:
            return None

        if len(measurements) == 1:
            return measurements[0].record.heart_rate

        for left, right in zip(
            measurements[:-1],
            measurements[1:],
        ):
            if left.load <= load <= right.load:

                hr_left = left.record.heart_rate
                hr_right = right.record.heart_rate

                if hr_left is None or hr_right is None:
                    return None

                factor = (
                    (load - left.load)
                    / (right.load - left.load)
                )

                return (
                    hr_left
                    + factor * (hr_right - hr_left)
                )

        # Außerhalb des Messbereichs:
        nearest = min(
            measurements,
            key=lambda m: abs(m.load - load),
        )

        return nearest.record.heart_rate


class LT1Method(ThresholdMethod, ABC):
    """
    Basisklasse für LT1-Methoden.
    """

    threshold_type = ThresholdType.LT1

    def __init__(self):
        super().__init__()


class LT2Method(ThresholdMethod, ABC):
    """
    Basisklasse für LT2-Methoden.
    """

    threshold_type = ThresholdType.LT2

    def __init__(self):
        super().__init__()


class ConsensusMethod(ThresholdMethod):
    """
    Konsens-Methode für beliebige Thresholds.

    Berechnet mehrere Threshold-Methoden und verwendet
    den Median der Ergebnisse als Konsenswert.

    Funktioniert sowohl für LT1 als auch LT2.
    """

    def __init__(
        self,
        name: str,
        threshold_type: ThresholdType,
        methods: list[ThresholdMethod],
    ) -> None:
        super().__init__()

        if not methods:
            raise ValueError(
                "Mindestens eine Threshold-Methode "
                "muss angegeben werden."
            )

        for method in methods:

            if (
                method.threshold_type
                != threshold_type
            ):
                raise ValueError(
                    "Alle Methoden müssen denselben "
                    "ThresholdType besitzen."
                )

        self.name = name
        self.threshold_type = threshold_type
        self.methods = methods

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult:

        results = [
            method.calculate(
                context,
                fit_result,
            )
            for method in self.methods
        ]

        loads = np.array(
            [
                result.load
                for result in results
            ],
            dtype=float,
        )

        lactates = np.array(
            [
                result.lactate
                for result in results
            ],
            dtype=float,
        )

        heart_rates = np.array(
            [
                result.heart_rate
                for result in results
                if result.heart_rate is not None
            ],
            dtype=float,
        )

        # Konsensleistung bestimmen
        load = float(
            np.median(loads)
        )

        # Laktat aus der Fitkurve interpolieren
        lactate = float(
            np.interp(
                load,
                fit_result.x_dense,
                fit_result.y_dense,
            )
        )

        # Ergebnis erzeugen
        # create_result interpoliert bereits
        # die Herzfrequenz bei dieser Leistung.
        result = self.create_result(
            context=context,
            load=load,
            lactate=lactate,
        )

        return result
