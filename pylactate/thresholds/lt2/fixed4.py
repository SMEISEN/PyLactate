from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import (
    FitResult,
    ThresholdResult,
)
from pylactate.thresholds.base import LT2Method
from pylactate.thresholds.utils import first_crossing


class Fixed4Method(LT2Method):

    name = "Fixed 4 mmol/l"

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
            4.0,
            start_idx=minimum_idx,
        )

        return self.create_result(
            context=context,
            load=load,
            lactate=lactate,
        )
