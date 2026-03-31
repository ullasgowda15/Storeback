from rest_framework.exceptions import APIException
from rest_framework import status


class OutOfStockError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "out_of_stock"
    default_detail = "This product is out of stock."


class EmptyCartError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "empty_cart"
    default_detail = "Your cart is empty."


class OrderCancellationError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "cannot_cancel"
    default_detail = "This order cannot be cancelled."


class DuplicateReviewError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "duplicate_review"
    default_detail = "You have already reviewed this product."