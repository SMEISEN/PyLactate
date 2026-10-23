from pylactate.model.enums import ThresholdType
from pylactate.thresholds.base import ConsensusMethod
from .dickhuth import DickhuthMethod
from .dmax import DmaxMethod
from .fixed4 import Fixed4Method
from .modified_dmax import ModifiedDmaxMethod


class ConsensusLT2Method(
    ConsensusMethod,
):

    def __init__(self) -> None:

        super().__init__(
            name="Consensus LT2",
            threshold_type=ThresholdType.LT2,
            methods=[
                Fixed4Method(),
                DmaxMethod(),
                DickhuthMethod(),
                ModifiedDmaxMethod(),
            ],
        )
