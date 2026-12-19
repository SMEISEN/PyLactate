from dataclasses import dataclass, field

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde

from pylactate.analysis.results import ComparisonResult, TestAnalysis, ThresholdComparisonResult, ThresholdResult
from pylactate.model.enums import ThresholdType
from pylactate.thresholds.lt1.consensus import ConsensusLT1Method
from pylactate.thresholds.lt2.consensus import ConsensusLT2Method


@dataclass(slots=True)
class TestComparison:
    analyses: list[TestAnalysis]

    lt1_method: type = ConsensusLT1Method
    lt2_method: type = ConsensusLT2Method

    _comparison: ComparisonResult | None = field(
        init=False,
        default=None,
    )

    @property
    def result(self) -> ComparisonResult:
        """
        Liefert das zuletzt berechnete
        Vergleichsergebnis.
        """

        if self._comparison is None:
            raise RuntimeError(
                "Es wurde noch kein Vergleich berechnet. "
                "Bitte zuerst compare() ausführen."
            )

        return self._comparison

    def compare(self) -> ComparisonResult:
        """
        Vergleicht zwei Tests anhand der gewählten
        LT1- und LT2-Methoden.

        Das Ergebnis wird intern gespeichert und bei
        weiteren Aufrufen wiederverwendet.
        """

        if self._comparison is not None:
            return self._comparison

        if len(self.analyses) != 2:
            raise ValueError(
                "TestComparison benötigt genau zwei Analysen."
            )

        if (
            self.analyses[0].load_unit
            != self.analyses[1].load_unit
        ):
            raise ValueError(
                "Die analysierten Tests verwenden "
                "unterschiedliche Last-Einheiten."
            )

        self._comparison = ComparisonResult(
            lt1=self._compare_threshold(
                threshold_type=ThresholdType.LT1,
                method_name=self.lt1_method().name,
            ),
            lt2=self._compare_threshold(
                threshold_type=ThresholdType.LT2,
                method_name=self.lt2_method().name,
            ),
        )

        return self._comparison

    def _compare_threshold(
        self,
        threshold_type: ThresholdType,
        method_name: str,
    ) -> ThresholdComparisonResult:

        reference = self._get_threshold(
            analysis=self.analyses[0],
            threshold_type=threshold_type,
            method_name=method_name,
        )

        comparison = self._get_threshold(
            analysis=self.analyses[1],
            threshold_type=threshold_type,
            method_name=method_name,
        )

        if reference.load_unit != comparison.load_unit:
            raise ValueError(
                "Die Last-Einheiten stimmen nicht überein: "
                f"{reference.load_unit} != "
                f"{comparison.load_unit}"
            )

        delta_heart_rate = None

        if (
            reference.heart_rate is not None
            and comparison.heart_rate is not None
        ):
            delta_heart_rate = (
                comparison.heart_rate
                - reference.heart_rate
            )

        result = ThresholdComparisonResult(
            reference=reference,
            comparison=comparison,
            delta_load=(
                comparison.load
                - reference.load
            ),
            delta_lactate=(
                comparison.lactate
                - reference.lactate
            ),
            delta_heart_rate=delta_heart_rate,
        )

        self._calculate_delta_statistics(
            reference=reference,
            comparison=comparison,
            result=result,
        )

        return result

    @staticmethod
    def _calculate_delta_statistics(
        reference: ThresholdResult,
        comparison: ThresholdResult,
        result: ThresholdComparisonResult,
    ) -> None:
        """
        Berechnet die Verteilung der Veränderung
        zwischen beiden Tests anhand der Monte-Carlo-
        Samples.

        delta = Vergleichstest - Referenztest
        """

        if (
            not reference.simulated_loads
            or not comparison.simulated_loads
        ):
            return

        reference_loads = np.asarray(
            reference.simulated_loads,
            dtype=float,
        )

        comparison_loads = np.asarray(
            comparison.simulated_loads,
            dtype=float,
        )

        # Unabhängige Monte-Carlo-Stichproben
        rng = np.random.default_rng(42)

        n_samples = 10000

        reference_samples = rng.choice(
            reference_loads,
            size=n_samples,
            replace=True,
        )

        comparison_samples = rng.choice(
            comparison_loads,
            size=n_samples,
            replace=True,
        )

        # Monte-Carlo-Differenzen im Ergebnis speichern
        delta_samples = (
            comparison_samples
            - reference_samples
        )

        result.simulated_delta_loads = delta_samples.tolist()

        result.delta_load_std = float(
            np.std(delta_samples)
        )

        result.delta_load_ci_lower = float(
            np.percentile(
                delta_samples,
                2.5,
            )
        )

        result.delta_load_ci_upper = float(
            np.percentile(
                delta_samples,
                97.5,
            )
        )

        result.overlap_coefficient = (
            TestComparison._calculate_overlap_coefficient(
                reference_samples=reference_loads,
                comparison_samples=comparison_loads,
            )
        )

    @staticmethod
    def _calculate_overlap_coefficient(
        reference_samples: np.ndarray,
        comparison_samples: np.ndarray,
        bins: int = 100,
    ) -> float:
        """
        Berechnet den Overlap Coefficient (OVL)
        zweier empirischer Verteilungen.

        OVL = 1.0
            vollständige Überlappung

        OVL = 0.0
            keine Überlappung
        """

        lower = min(
            float(reference_samples.min()),
            float(comparison_samples.min()),
        )

        upper = max(
            float(reference_samples.max()),
            float(comparison_samples.max()),
        )

        if np.isclose(lower, upper):
            return 1.0

        reference_hist, edges = np.histogram(
            reference_samples,
            bins=bins,
            range=(lower, upper),
            density=True,
        )

        comparison_hist, _ = np.histogram(
            comparison_samples,
            bins=bins,
            range=(lower, upper),
            density=True,
        )

        bin_width = edges[1] - edges[0]

        overlap = (
            np.sum(
                np.minimum(
                    reference_hist,
                    comparison_hist,
                )
            )
            * bin_width
        )

        return float(overlap)

    @staticmethod
    def _get_threshold(
        analysis: TestAnalysis,
        threshold_type: ThresholdType,
        method_name: str,
    ) -> ThresholdResult:

        thresholds = (
            analysis.selected_fit.thresholds[
                threshold_type
            ]
        )

        if not thresholds:
            raise ValueError(
                f"Keine {threshold_type.name}-Thresholds vorhanden."
            )

        for threshold in thresholds:

            if threshold.method_name == method_name:
                return threshold

        raise ValueError(
            f"Schwellenmethode '{method_name}' "
            f"für {threshold_type.name} nicht gefunden. "
            f"Verfügbare Methoden: "
            f"{[t.method_name for t in thresholds]}"
        )

    def print(self) -> None:
        """
        Gibt eine kompakte Zusammenfassung des
        Testvergleichs auf der Konsole aus.
        """

        if self._comparison is None:
            self.compare()

        self._print_threshold(
            "LT1",
            self.result.lt1,
        )

        self._print_threshold(
            "LT2",
            self.result.lt2,
        )

    def plot(self) -> None:
        """
        Visualisiert die Monte-Carlo-Verteilungen
        sowie die Delta-Verteilungen von LT1 und LT2.
        """

        if self._comparison is None:
            self.compare()

        fig, axes = plt.subplots(
            nrows=2,
            ncols=2,
            figsize=(14, 10),
        )

        self._plot_threshold_distribution(
            ax=axes[0, 0],
            title="LT1",
            comparison=self.result.lt1,
        )

        self._plot_threshold_distribution(
            ax=axes[0, 1],
            title="LT2",
            comparison=self.result.lt2,
        )

        self._plot_delta_distribution(
            ax=axes[1, 0],
            title="LT1",
            comparison=self.result.lt1,
        )

        self._plot_delta_distribution(
            ax=axes[1, 1],
            title="LT2",
            comparison=self.result.lt2,
        )

        plt.tight_layout()
        plt.show()

    @staticmethod
    def _plot_threshold_distribution(
        ax,
        title: str,
        comparison: ThresholdComparisonResult,
    ) -> None:

        if (
            not comparison.reference.simulated_loads
            or not comparison.comparison.simulated_loads
        ):
            ax.set_title(
                f"{title}\nKeine Monte-Carlo-Daten"
            )
            return

        reference = np.asarray(
            comparison.reference.simulated_loads
        )

        comparison_loads = np.asarray(
            comparison.comparison.simulated_loads
        )

        xmin = min(
            reference.min(),
            comparison_loads.min(),
        )

        xmax = max(
            reference.max(),
            comparison_loads.max(),
        )

        padding = (
            xmax - xmin
        ) * 0.1

        x = np.linspace(
            xmin - padding,
            xmax + padding,
            500,
        )

        kde_reference = gaussian_kde(
            reference
        )

        kde_comparison = gaussian_kde(
            comparison_loads
        )

        y_reference = kde_reference(x)
        y_comparison = kde_comparison(x)

        ax.plot(
            x,
            y_reference,
            label="Referenz",
            linewidth=2,
        )

        ax.plot(
            x,
            y_comparison,
            label="Vergleich",
            linewidth=2,
        )

        ax.fill_between(
            x,
            y_reference,
            alpha=0.25,
        )

        ax.fill_between(
            x,
            y_comparison,
            alpha=0.25,
        )

        ax.axvline(
            comparison.reference.load,
            linestyle="--",
        )

        ax.axvline(
            comparison.comparison.load,
            linestyle="--",
        )

        title_text = title

        if comparison.overlap_coefficient is not None:
            title_text += (
                f"\nOVL = "
                f"{comparison.overlap_coefficient:.3f}"
            )

        ax.set_title(title_text)

        unit = (
            comparison.reference.load_unit
        )

        if unit == "km/h":
            xlabel = (
                "Geschwindigkeit [km/h]"
            )
        else:
            xlabel = (
                "Leistung [W]"
            )

        ax.set_xlabel(
            xlabel
        )

        ax.set_ylabel(
            "Dichte"
        )

        ax.legend()

    @staticmethod
    def _plot_delta_distribution(
        ax,
        title: str,
        comparison: ThresholdComparisonResult,
    ) -> None:

        if not comparison.simulated_delta_loads:
            ax.set_title(
                f"{title}\nKeine Monte-Carlo-Daten"
            )
            return

        delta = np.asarray(
            comparison.simulated_delta_loads,
            dtype=float,
        )

        padding = (
            delta.max()
            - delta.min()
        ) * 0.1

        x = np.linspace(
            delta.min() - padding,
            delta.max() + padding,
            500,
        )

        kde = gaussian_kde(
            delta
        )

        y = kde(x)

        mean_delta = float(
            np.mean(delta)
        )

        ci_lower = comparison.delta_load_ci_lower
        ci_upper = comparison.delta_load_ci_upper

        ax.plot(
            x,
            y,
            linewidth=2,
        )

        ax.fill_between(
            x,
            y,
            alpha=0.3,
        )

        ax.axvline(
            0,
            color="red",
            linestyle="--",
            label="keine Veränderung",
        )

        ax.axvline(
            mean_delta,
            color="green",
            linestyle="-",
            label=(
                f"Δ = {mean_delta:.2f} "
                f"{comparison.reference.load_unit}"
            ),
        )

        ax.axvline(
            ci_lower,
            color="black",
            linestyle=":",
        )

        ax.axvline(
            ci_upper,
            color="black",
            linestyle=":",
        )

        ax.set_title(
            f"{title} Δ-Verteilung"
        )

        ax.set_xlabel(
            f"Δ {comparison.reference.load_label}"
        )

        ax.set_ylabel(
            "Dichte"
        )

        ax.legend()

    @staticmethod
    def _print_threshold(
        title: str,
        comparison: ThresholdComparisonResult,
    ) -> None:
        print()
        print("=" * 50)
        print(title)
        print("=" * 50)

        print(
            f"Referenz:      "
            f"{comparison.reference.load_string}"
        )

        print(
            f"Vergleich:     "
            f"{comparison.comparison.load_string}"
        )

        print(
            f"Delta:         "
            f"{comparison.delta_load:+.2f} "
            f"{comparison.reference.load_unit}"
        )

        if comparison.delta_heart_rate is not None:
            print(
                f"Herzfrequenz:  "
                f"{comparison.delta_heart_rate:+.0f} bpm"
            )

        if (
            comparison.delta_load_ci_lower is not None
            and comparison.delta_load_ci_upper is not None
        ):
            print(
                "95%-CI:       "
                f"[{comparison.delta_load_ci_lower:.2f}, "
                f"{comparison.delta_load_ci_upper:.2f}] "
                f"{comparison.reference.load_unit}"
            )

        if comparison.overlap_coefficient is not None:
            print(
                f"OVL:           "
                f"{comparison.overlap_coefficient:.3f}"
            )

            print(
                "Interpretation:"
                f" {TestComparison._interpret_overlap(comparison.overlap_coefficient)}"
            )


    @staticmethod
    def _interpret_overlap(
        overlap: float,
    ) -> str:
        """
        Einfache Interpretation des
        Overlap Coefficient.
        """

        if overlap < 0.20:
            return "sehr deutliche Veränderung"

        if overlap < 0.40:
            return "deutliche Veränderung"

        if overlap < 0.70:
            return "moderate Veränderung"

        return "starke Überlappung"
