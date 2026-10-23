from pylactate.model.enums import ThresholdType
from pylactate.thresholds.base import ConsensusMethod

from .baseline05 import Baseline05Method
from .baseline10 import Baseline10Method
from .baldari import BaldariMethod
from .fixed2 import Fixed2Method


class ConsensusLT1Method(
    ConsensusMethod,
):

    def __init__(self) -> None:

        super().__init__(
            name="Consensus LT1",
            threshold_type=ThresholdType.LT1,
            methods=[
                Baseline05Method(),
                Baseline10Method(),
                BaldariMethod(),
                Fixed2Method()
            ],
        )
