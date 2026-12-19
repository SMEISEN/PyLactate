from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.thresholds.base import (
    LT1Method,
    LT2Method,
)
from pylactate.thresholds.lt1.dickhuth import (
    MinimumLactateEquivalentMethod,
)
from pylactate.thresholds.utils import (
    first_crossing,
)


class DickhuthMethod(LT2Method):
    """
    Dickhuth-Schwelle.

    Definition:

        LT1 + 1.5 mmol/l

    Die verwendete LT1-Methode kann
    konfiguriert werden.
    """

    name = "Dickhuth"

    def __init__(
        self,
        lt1_method: LT1Method | None = None,
    ) -> None:
        super().__init__()

        self.lt1_method = (
            lt1_method
            if lt1_method is not None
            else MinimumLactateEquivalentMethod()
        )

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult | None:

        lt1_result = (
            self.lt1_method.calculate(
                context=context,
                fit_result=fit_result,
            )
        )

        target = (
            lt1_result.lactate
            + 1.5
        )

        lt1_idx = int(
            np.argmin(
                np.abs(
                    fit_result.x_dense
                    - lt1_result.load
                )
            )
        )

        load, lactate = first_crossing(
            fit_result.x_dense,
            fit_result.y_dense,
            target,
            start_idx=lt1_idx,
        )

        return self.create_result(
            context=context,
            load=load,
            lactate=lactate,
        )
