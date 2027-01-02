"""WSGI application and local HTTP server for tax calculations."""

import argparse
import json
import sys
from collections.abc import Callable
from http import HTTPStatus
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, WSGIRequestHandler

from taxcalc import __version__
from taxcalc.api import business_result, contract_result, vat_result, years_result
from taxcalc.requests import (
    BAD_REQUEST,
    INVALID_VALUE,
    RequestFailure,
    calculate,
    error_body,
    parse_body,
)

MAX_BODY = 65536
FAILURE_STATUS = {BAD_REQUEST: 400, INVALID_VALUE: 422}


def _response(
    start_response: Callable, status: int, data: dict, allow: str | None = None
) -> list[bytes]:
    """Serialize a JSON response with its byte length."""
    body = json.dumps(data).encode("utf-8")
    headers = [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body))),
    ]
    if allow is not None:
        headers.append(("Allow", allow))
    start_response(f"{status} {HTTPStatus(status).phrase}", headers)
    return [body]


def _health() -> dict:
    """Return the server health and package version."""
    return {"status": "ok", "version": __version__}


ROUTES = {
    "/v1/health": ("GET", _health),
    "/v1/years": ("GET", years_result),
    "/v1/contract": ("POST", contract_result),
    "/v1/business": ("POST", business_result),
    "/v1/vat": ("POST", vat_result),
}


class _HttpError(Exception):
    """An HTTP error with a stable JSON error code."""

    def __init__(self, status: int, code: str, message: str, allow: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.allow = allow


def _content_length(environ: dict) -> int:
    """Validate Content-Length before touching the input stream."""
    raw = environ.get("CONTENT_LENGTH", "")
    if raw in (None, ""):
        return 0
    try:
        length = int(raw)
    except (TypeError, ValueError, OverflowError) as error:
        raise _HttpError(400, BAD_REQUEST, "Content-Length: expected an integer") from error
    if length < 0:
        raise _HttpError(400, BAD_REQUEST, "Content-Length: expected a non-negative integer")
    if length > MAX_BODY:
        raise _HttpError(413, "too_large", "Request body too large")
    return length


def _read_json(environ: dict) -> object:
    """Read and decode a JSON request body."""
    length = _content_length(environ)
    try:
        body = environ["wsgi.input"].read(length)
    except ValueError as error:
        raise _HttpError(400, BAD_REQUEST, str(error)) from error
    return parse_body(body)


def _dispatch(environ: dict) -> dict:
    """Route a request and calculate its result."""
    route = ROUTES.get(environ.get("PATH_INFO"))
    if route is None:
        raise _HttpError(404, "not_found", "Not found")
    method, handler = route
    if environ.get("REQUEST_METHOD") != method:
        raise _HttpError(405, "method_not_allowed", "Method not allowed", allow=method)
    if method == "GET":
        return handler()
    return calculate(handler, _read_json(environ))


def application(environ: dict, start_response: Callable) -> list[bytes]:
    """Handle one WSGI request."""
    try:
        data = _dispatch(environ)
    except RequestFailure as failure:
        body = error_body(failure.code, failure.message)
        return _response(start_response, FAILURE_STATUS[failure.code], body)
    except _HttpError as error:
        body = error_body(error.code, error.message)
        return _response(start_response, error.status, body, error.allow)
    return _response(start_response, 200, data)


class ApiServer(ThreadingMixIn, WSGIServer):
    """Threaded WSGI server that does not wait for request threads."""

    daemon_threads = True


class ApiHandler(WSGIRequestHandler):
    """WSGI request handler with a bounded connection wait."""

    timeout = 10


def create_server(port: int) -> ApiServer:
    """Create a server bound only to the loopback interface."""
    server = ApiServer(("127.0.0.1", port), ApiHandler)
    configured = False
    try:
        server.set_app(application)
        configured = True
    finally:
        if not configured:
            server.server_close()
    return server


def main(argv: list[str] | None = None) -> int:
    """Run the local server until interrupted."""
    parser = argparse.ArgumentParser(description="Serve the tax calculator API locally.")
    parser.add_argument("--port", type=int, default=8660)
    args = parser.parse_args(argv)
    try:
        server = create_server(args.port)
    except (OSError, OverflowError) as error:
        print(str(error), file=sys.stderr)
        return 1
    try:
        print(f"Serving on http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
