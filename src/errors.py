"""Domain errors raised by services. Routes turn them into HTTP responses (routes/error_handlers.py)."""


class AppError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class NotFoundError(AppError):
    """The resource named in the URL does not exist."""


class InvalidRequestError(AppError):
    """The request is well-formed but refers to something invalid (e.g. an unknown menu item)."""


class ConflictError(AppError):
    """The request is valid but not allowed in the resource's current state (e.g. a bad transition)."""
