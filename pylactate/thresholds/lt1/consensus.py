from pylactate.model.enums import ThresholdType
from pylactate.thresholds.base import ConsensusMethod, ThresholdMethod

from .baseline05 import Baseline05Method
from .loglog import LogLogMethod


class ConsensusLT1Method(ConsensusMethod):

    def __init__(
        self,
        methods: list[ThresholdMethod] | None = None,
    ) -> None:

        if methods is None:
            methods = [
                Baseline05Method(),
                LogLogMethod(),
            ]

        super().__init__(
            name="Consensus LT1",
            threshold_type=ThresholdType.LT1,
            methods=methods,
        )
