"""Errors raised by the messaging services.

Each error carries the HTTP status and the ``code`` used in the shared error
envelope ``{"error": {"code": ..., "message": ...}}``.
"""


class MessagingError(Exception):
    status_code = 400
    code = "BAD_REQUEST"
    message = "The request could not be processed."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        if message:
            self.message = message


class NotAuthenticated(MessagingError):
    status_code = 401
    code = "UNAUTHORIZED"
    message = "Please sign in to continue."


class Forbidden(MessagingError):
    status_code = 403
    code = "FORBIDDEN"
    message = "You do not have access to this item."


class UserNotAvailable(MessagingError):
    status_code = 403
    code = "USER_NOT_AVAILABLE"
    message = "This user is not available."


class NotFound(MessagingError):
    status_code = 404
    code = "NOT_FOUND"
    message = "The item was not found."


class InvalidInput(MessagingError):
    status_code = 422
    code = "VALIDATION_ERROR"
    message = "The input is not valid."
