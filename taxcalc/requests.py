"""Reading JSON requests and sorting their errors, shared by the server and the bridge."""

import json
from collections.abc import Callable
from decimal import Decimal, InvalidOperation

from taxcalc.api import RequestError

BAD_REQUEST = "bad_request"
INVALID_VALUE = "invalid_value"


class RequestFailure(Exception):
    """A refused request with a stable error code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def error_body(code: str, message: str) -> dict:
    """Build the public error object."""
    return {"error": {"code": code, "message": message}}


def parse_body(body: str | bytes) -> object:
    """Decode a JSON body, keeping fractions as exact decimals."""
    try:
        return json.loads(body, parse_float=Decimal)
    except InvalidOperation as error:
        raise RequestFailure(BAD_REQUEST, "JSON number out of range") from error
    except (ValueError, RecursionError) as error:
        raise RequestFailure(BAD_REQUEST, str(error)) from error


def calculate(handler: Callable, data: object) -> dict:
    """Run a calculation and tell a malformed request from a refused value."""
    try:
        return handler(data)
    except RequestError as error:
        raise RequestFailure(BAD_REQUEST, str(error)) from error
    except ValueError as error:
        raise RequestFailure(INVALID_VALUE, str(error)) from error
