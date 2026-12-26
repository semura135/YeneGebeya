from app.modules.listings.errors import ListingError


class AlreadyExpressedInterest(ListingError):
    status_code = 409
    code = "ALREADY_EXISTS"
    message = "You have already expressed interest."


class ItemNotAvailable(ListingError):
    status_code = 409
    code = "ITEM_NOT_AVAILABLE"
    message = "This item has already been reserved."


class InvalidGiveaway(ListingError):
    status_code = 422
    code = "WRONG_LISTING_TYPE"
    message = "This action is only available for giveaway listings."


class InvalidGiveawayAction(ListingError):
    status_code = 409
    code = "INVALID_TRANSITION"
    message = "This giveaway action cannot be performed."