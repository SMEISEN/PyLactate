from pylactate.model.enums import ThresholdType
from pylactate.thresholds.base import ConsensusMethod, ThresholdMethod
from .dickhuth import DickhuthMethod
from .dmax import DmaxMethod
from .fixed4 import Fixed4Method
from .modified_dmax import ModifiedDmaxMethod


class ConsensusLT2Method(ConsensusMethod):

    def __init__(
        self,
        methods: list[ThresholdMethod] | None = None,
    ) -> None:

        if methods is None:
            methods = [
                Fixed4Method(),
                DmaxMethod(),
                DickhuthMethod(),
                ModifiedDmaxMethod(),
            ]

        super().__init__(
            name="Consensus LT2",
            threshold_type=ThresholdType.LT2,
            methods=methods,
        )
