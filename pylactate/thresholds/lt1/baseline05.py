from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.model.enums import PointClass
from pylactate.thresholds.base import LT1Method
from pylactate.thresholds.utils import first_crossing


class Baseline05Method(LT1Method):

    name = "Baseline + 0.5 mmol/l"

    def __init__(
        self,
        baseline_method: str = "min",
        n_values: int | None = None,
    ) -> None:
        super().__init__()

        if baseline_method not in {
            "min",
            "mean",
            "first",
        }:
            raise ValueError(
                "baseline_method muss "
                "'min', 'mean' oder 'first' sein."
            )

        if n_values is not None and n_values < 1:
            raise ValueError(
                "n_values muss >= 1 sein."
            )

        self.baseline_method = baseline_method
        self.n_values = n_values

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult:

        measurements = self.get_fit_measurements(
            context
        )

        values = [
            m.record.lactate_value
            for m in measurements
        ]

        if self.n_values is not None:
            values = values[: self.n_values]

        if not values:
            raise ValueError(
                "Keine Messwerte vorhanden."
            )

        if self.baseline_method == "min":
            baseline = min(values)

        elif self.baseline_method == "mean":
            baseline = float(
                np.mean(values)
            )

        elif self.baseline_method == "first":
            baseline = values[0]

        else:
            raise ValueError(
                "Ungültige baseline_method. "
                "Erlaubt sind: "
                "'min', 'mean', 'first'."
            )

        target = baseline + 0.5

        baseline_idx = int(
            np.argmin(fit_result.y_dense)
        )

        load, lactate = first_crossing(
            fit_result.x_dense,
            fit_result.y_dense,
            target,
            start_idx=baseline_idx,
        )

        return self.create_result(
            context=context,
            load=load,
            lactate=lactate,
        )
