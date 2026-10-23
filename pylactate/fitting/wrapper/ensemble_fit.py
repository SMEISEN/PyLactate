from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import FitResult
from pylactate.fitting.base import FitStrategy

from pylactate.fitting.methods.polynomial_fit import PolynomialFit
from pylactate.fitting.methods.cubicspline_fit import CubicSplineFit
from pylactate.fitting.methods.gompertz_fit import GompertzFit


class EnsembleFit(FitStrategy):

    def __init__(
        self,
        fit_methods: list[FitStrategy] | None = None,
        extrapolation_factor: float = 0.2,
    ) -> None:

        super().__init__(
            extrapolation_factor=extrapolation_factor,
        )

        self.fit_methods = (
            fit_methods
            if fit_methods is not None
            else [
                CubicSplineFit(),
                PolynomialFit(
                    degree=3,
                ),
                GompertzFit()
            ]
        )

        if len(self.fit_methods) < 2:
            raise ValueError(
                "EnsembleFit benötigt mindestens "
                "zwei Fit-Methoden."
            )

        self.name = "Ensemble Fit"

    def fit(
        self,
        context: AnalysisContext,
    ) -> FitResult:

        fit_results = [
            fit_method.fit(
                context,
            )
            for fit_method in self.fit_methods
        ]

        reference_result = (
            fit_results[0]
        )

        curves = np.asarray(
            [
                result.y_dense
                for result in fit_results
            ]
        )

        mean_curve = np.mean(
            curves,
            axis=0,
        )

        lower_band = np.percentile(
            curves,
            2.5,
            axis=0,
        )

        upper_band = np.percentile(
            curves,
            97.5,
            axis=0,
        )

        r_squared = float(
            np.mean(
                [
                    result.r_squared
                    for result in fit_results
                ]
            )
        )

        rmse = float(
            np.mean(
                [
                    result.rmse
                    for result in fit_results
                ]
            )
        )

        confidence_score = float(
            np.mean(
                [
                    result.confidence_score
                    for result in fit_results
                ]
            )
        )

        return FitResult(
            strategy_name=self.name,
            x_dense=reference_result.x_dense,
            y_dense=mean_curve,
            fitted_model=None,
            r_squared=r_squared,
            rmse=rmse,
            confidence_score=confidence_score,
            lower_band=lower_band,
            upper_band=upper_band,
            simulation_results=fit_results,
        )
