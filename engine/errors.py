class KnapError(Exception):
    """Base for domain errors; `code` is stable and safe to expose to clients."""

    code = "KNAP_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidFact(KnapError):
    code = "INVALID_FACT"


class InfeasibleSelection(KnapError):
    code = "ILP_INFEASIBLE"


class LLMUnavailable(KnapError):
    code = "LLM_UNAVAILABLE"


class NotFound(KnapError):
    code = "NOT_FOUND"


class Conflict(KnapError):
    code = "CONFLICT"


class Unauthorized(KnapError):
    code = "UNAUTHORIZED"
