from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.thresholds.base import LT1Method
from pylactate.thresholds.utils import first_crossing


class Fixed2Method(LT1Method):
    """
    LT1 über feste 2 mmol/l.

    Verwendet die erste Überschreitung
    von 2.0 mmol/l auf der Fitkurve.
    """

    name = "Fixed 2 mmol/l"

    def __init__(self):
        super().__init__()

    def calculate(
        self,
        context: AnalysisContext,
        fit_result: FitResult,
    ) -> ThresholdResult:

        minimum_idx = int(
            np.argmin(
                fit_result.y_dense
            )
        )

        load, lactate = first_crossing(
            fit_result.x_dense,
            fit_result.y_dense,
            2.0,
            start_idx=minimum_idx,
        )

        return self.create_result(
            context=context,
            load=load,
            lactate=lactate,
        )
