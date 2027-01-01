"""WSGI application and local server tests."""

import http.client
import io
import json
import threading
from http import HTTPStatus
from unittest.mock import Mock, patch

import pytest

from taxcalc import __version__
from taxcalc.api import contract_result, years_result
from taxcalc.server import ApiHandler, ApiServer, application, create_server, main


def _request(method, path, body=b"", content_length=None, stream=None):
    """Call the WSGI application and capture its response."""
    if content_length is None:
        content_length = str(len(body))
    if stream is None:
        stream = io.BytesIO(body)
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": content_length,
        "wsgi.input": stream,
    }
    captured = {}

    def start_response(status, headers):
        """Capture status and headers."""
        captured["status"] = status
        captured["headers"] = dict(headers)

    response = b"".join(application(environ, start_response))
    return captured["status"], captured["headers"], response


def test_health_returns_status_version_and_json_headers():
    status, headers, body = _request("GET", "/v1/health")
    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json"
    assert headers["Content-Length"] == str(len(body))
    assert json.loads(body) == {"status": "ok", "version": __version__}


def test_years_returns_the_available_year_result():
    status, _, body = _request("GET", "/v1/years")
    assert status == "200 OK"
    assert json.loads(body) == years_result()


def test_contract_returns_the_first_month_net():
    request = json.dumps({"kind": "employment", "amounts": [8000], "year": 2027}).encode()

    status, _, body = _request("POST", "/v1/contract", request)
    assert status == "200 OK"
    assert json.loads(body)["months"][0]["net"] == "5783.91"


def test_business_returns_the_scale_year_net():
    request = json.dumps({"amounts": [15000], "year": 2027, "costs": 1000}).encode()

    status, _, body = _request("POST", "/v1/business", request)
    assert status == "200 OK"
    assert json.loads(body)["scale"]["year"]["net"] == "112190.48"


def test_vat_returns_the_converted_amounts():
    status, _, body = _request("POST", "/v1/vat", b'{"amount": 100}')
    assert status == "200 OK"
    assert json.loads(body) == {"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23}


@pytest.mark.parametrize(
    "body, content_length",
    [
        (b"", None),
        (b"[]", None),
        (b"{", None),
        (b'{"amount": "\xff"}', None),
        (b'{"amount": ' + b"1" * 5000 + b"}", None),
        (b"(" * 60000, None),
        (b'{"amount": NaN}', None),
        (b'{"amount": 100, "unknown": 1}', None),
        (b"{}", "abc"),
        (b"{}", "-1"),
    ],
)
def test_bad_requests_return_400_bad_request(body, content_length):
    status, headers, response = _request("POST", "/v1/vat", body, content_length=content_length)
    assert status == "400 Bad Request"
    assert json.loads(response)["error"]["code"] == "bad_request"
    assert headers["Content-Length"] == str(len(response))


def test_calculation_value_error_returns_422_with_unchanged_message():
    data = {"kind": "employment", "amounts": [8000], "year": 2024}
    with pytest.raises(ValueError) as error:
        contract_result(data)
    request = json.dumps(data).encode()

    status, _, response = _request("POST", "/v1/contract", request)
    assert status == f"422 {HTTPStatus(422).phrase}"
    payload = json.loads(response)
    assert payload["error"]["code"] == "invalid_value"
    assert payload["error"]["message"] == str(error.value)


@pytest.mark.parametrize(
    "path, template",
    [
        ("/v1/vat", '{"amount": %s}'),
        ("/v1/contract", '{"kind": "employment", "amounts": [8000], "author_percent": %s}'),
    ],
)
@pytest.mark.parametrize("number", ["1e5000000", "1e9999999999", "1e-9999999999", "0e9999999999"])
def test_extreme_numbers_return_a_short_422(path, template, number):
    status, _, response = _request("POST", path, (template % number).encode())
    assert status.startswith("422 ")
    assert json.loads(response)["error"]["code"] == "invalid_value"
    assert len(response) < 1000


def test_number_beyond_the_decimal_range_returns_400():
    status, _, response = _request("POST", "/v1/vat", b'{"amount": 1e9999999999999999999}')
    assert status == "400 Bad Request"
    assert json.loads(response) == {
        "error": {"code": "bad_request", "message": "JSON number out of range"}
    }


def test_exponent_notation_equals_the_plain_number():
    assert _request("POST", "/v1/vat", b'{"amount": 8e3}') == _request(
        "POST", "/v1/vat", b'{"amount": 8000}'
    )


def test_unknown_path_returns_404():
    status, _, response = _request("GET", "/v2/years")
    assert status == "404 Not Found"
    assert json.loads(response)["error"]["code"] == "not_found"


def test_known_path_with_wrong_method_returns_405_and_allow():
    status, headers, response = _request("GET", "/v1/vat")
    assert status == "405 Method Not Allowed"
    assert headers["Allow"] == "POST"
    assert json.loads(response)["error"]["code"] == "method_not_allowed"


def test_oversized_body_is_rejected_without_reading():
    stream = Mock()
    stream.read.return_value = b""

    status, _, response = _request("POST", "/v1/vat", b"{}", content_length="65537", stream=stream)
    assert status.split(" ", 1)[0] == "413"
    assert json.loads(response)["error"]["code"] == "too_large"
    assert stream.read.call_count == 0


def test_surrogate_in_calculation_error_is_escaped_json():
    status, _, response = _request("POST", "/v1/vat", b'{"amount": "\\ud800"}')
    assert status == f"422 {HTTPStatus(422).phrase}"
    payload = json.loads(response)
    assert payload["error"]["code"] == "invalid_value"
    assert payload["error"]["message"][1] == "\ud800"
    assert b"\\ud800" in response


def test_server_classes_set_threading_and_timeout():
    assert ApiServer.daemon_threads is True
    assert ApiHandler.timeout == 10


def test_create_server_closes_socket_when_set_app_fails():
    with patch.object(
        ApiServer, "set_app", autospec=True, side_effect=RuntimeError("set app failed")
    ) as set_app:
        with pytest.raises(RuntimeError, match="set app failed"):
            create_server(0)
    server = set_app.call_args.args[0]
    try:
        assert server.socket.fileno() == -1
    finally:
        server.server_close()


def test_real_connection_serves_years_and_vat():
    server = create_server(0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    try:
        thread.start()
        assert server.server_address[0] == "127.0.0.1"
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        try:
            connection.request("GET", "/v1/years")
            response = connection.getresponse()
            years_body = response.read()
            assert response.status == 200
            assert json.loads(years_body) == years_result()

            connection.request(
                "POST",
                "/v1/vat",
                body=b'{"amount": 100}',
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            vat_body = response.read()
            assert response.status == 200
            assert json.loads(vat_body) == {
                "net": "100.00",
                "vat": "23.00",
                "gross": "123.00",
                "rate": 23,
            }
        finally:
            connection.close()
    finally:
        if thread.is_alive():
            server.shutdown()
            thread.join(timeout=5)
        server.server_close()
    assert thread.is_alive() is False


def test_real_connection_closes_server_when_thread_start_fails():
    server = create_server(0)
    try:
        with (
            patch(f"{__name__}.create_server", return_value=server),
            patch.object(threading.Thread, "start", side_effect=RuntimeError("start failed")),
        ):
            with pytest.raises(RuntimeError, match="start failed"):
                test_real_connection_serves_years_and_vat()
        assert server.socket.fileno() == -1
    finally:
        server.server_close()


def test_main_returns_one_for_occupied_port(capsys):
    server = create_server(0)
    try:
        result = main(["--port", str(server.server_port)])
        captured = capsys.readouterr()
        assert result == 1
        assert captured.out == ""
        assert len(captured.err.splitlines()) == 1
    finally:
        server.server_close()


def test_main_returns_one_for_out_of_range_port(capsys):
    result = main(["--port", "99999"])
    captured = capsys.readouterr()
    assert result == 1
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1


def test_main_closes_server_after_keyboard_interrupt(capsys):
    server = create_server(0)
    address = f"http://127.0.0.1:{server.server_port}"
    try:
        with (
            patch("taxcalc.server.create_server", return_value=server),
            patch.object(server, "serve_forever", side_effect=KeyboardInterrupt),
        ):
            result = main([])
        captured = capsys.readouterr()
        assert result == 0
        assert captured.out == f"Serving on {address}\n"
        assert captured.err == ""
        assert server.socket.fileno() == -1
    finally:
        server.server_close()


def test_main_closes_server_when_address_print_fails():
    server = create_server(0)
    try:
        with (
            patch("taxcalc.server.create_server", return_value=server),
            patch("builtins.print", side_effect=BrokenPipeError("broken pipe")),
        ):
            with pytest.raises(BrokenPipeError, match="broken pipe"):
                main([])
        assert server.socket.fileno() == -1
    finally:
        server.server_close()
