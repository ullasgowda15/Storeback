from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        # Check if the exception has a custom code directly
        error_code = getattr(exc, "default_code", None)

        # Fall back to status-based code if no custom code
        if not error_code or error_code == "invalid":
            error_code = _get_error_code(response.status_code)

        message = _extract_message(response.data)

        response.data = {
            "status": response.status_code,
            "error": error_code,
            "message": message,
            "details": _normalize_details(response.data),
        }

    else:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Unhandled exception: {exc}", exc_info=True)

        response = Response(
            {
                "status": 500,
                "error": "server_error",
                "message": "An unexpected error occurred.",
                "details": None,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response


def _get_error_code(status_code):
    """Map HTTP status codes to readable error codes."""
    codes = {
        400: "validation_error",
        401: "authentication_required",
        403: "permission_denied",
        404: "not_found",
        405: "method_not_allowed",
        429: "rate_limit_exceeded",
        500: "server_error",
    }
    return codes.get(status_code, "error")


def _extract_message(data):
    """Pull a single human-readable message from the error data."""
    if isinstance(data, dict):
        # Try common keys first
        for key in ["detail", "message", "non_field_errors"]:
            if key in data:
                value = data[key]
                if isinstance(value, list):
                    return str(value[0])
                return str(value)
        # Fall back to first field error
        first_value = next(iter(data.values()))
        if isinstance(first_value, list):
            return str(first_value[0])
        return str(first_value)

    if isinstance(data, list):
        return str(data[0])

    return str(data)


def _normalize_details(data):
    """Ensure details is always a dict or None."""
    if isinstance(data, dict):
        return data
    if isinstance(data, list):
        return {"errors": data}
    return None
