"""Errors raised by the listing services.

Each error carries the HTTP status and the ``code`` used in the shared error
envelope ``{"error": {"code": ..., "message": ...}}``.
"""


class ListingError(Exception):
    status_code = 400
    code = "BAD_REQUEST"
    message = "The request could not be processed."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        if message:
            self.message = message


class NotAuthenticated(ListingError):
    status_code = 401
    code = "UNAUTHORIZED"
    message = "Please sign in to continue."


class Forbidden(ListingError):
    status_code = 403
    code = "FORBIDDEN"
    message = "You can only change your own listings."


class ListingNotFound(ListingError):
    status_code = 404
    code = "NOT_FOUND"
    message = "The listing was not found."


class InvalidTransition(ListingError):
    status_code = 409
    code = "INVALID_TRANSITION"
    message = "This listing cannot be changed to that status."


class ListingReserved(ListingError):
    status_code = 409
    code = "LISTING_RESERVED"
    message = "This item is reserved. Cancel the giveaway selection or exchange first."


class WrongListingType(ListingError):
    status_code = 422
    code = "WRONG_LISTING_TYPE"
    message = "Only a sale listing can be marked as sold."


class InvalidInput(ListingError):
    status_code = 422
    code = "VALIDATION_ERROR"
    message = "The input is not valid."