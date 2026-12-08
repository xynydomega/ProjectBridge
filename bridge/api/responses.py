def success_response(data, message="Request completed successfully."):
    """Create a consistent successful API response."""
    return {
        "success": True,
        "message": message,
        "data": data,
        "error": None
    }


def error_response(code, message):
    """Create a consistent failed API response."""
    return {
        "success": False,
        "message": "Request failed.",
        "data": None,
        "error": {
            "code": code,
            "message": message
        }
    }
