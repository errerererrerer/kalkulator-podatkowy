# Local tax API
[Polish version](api.pl.md)
## Start the server
Run from the repository directory with Python 3.11 or newer:
`python3 -m taxcalc.server`
The server listens only on `127.0.0.1:8660`. Use `--port` to choose another port:
`python3 -m taxcalc.server --port 8661`
Stop it with Ctrl+C. No account, password, CORS support, request log, or external library is required.
## JSON conventions
Every response has `Content-Type: application/json` and a `Content-Length` equal to its byte length. Responses use the default `json.dumps` encoding, so non-ASCII characters and unpaired surrogates are escaped. Request bodies must be JSON objects and are limited to 65536 bytes (`MAX_BODY`). JSON numbers are decoded without binary floats; amount and percent fields also accept strings with a dot or comma. Response amounts are strings with a dot and two decimal places.
## GET /v1/health
Returns `status` (`ok`) and `version` (the `taxcalc.__version__` value).
`curl -sS http://127.0.0.1:8660/v1/health`
Response: `{"status": "ok", "version": "0.3.0"}`
## GET /v1/years
Returns `years`, the list from `available_years()`, and `default`, the last available year.
`curl -sS http://127.0.0.1:8660/v1/years`
Response: `{"years": [2025, 2026, 2027], "default": 2027}`
## POST /v1/contract
Calculates 12 monthly payslips, their annual total, and the yearly settlement.
Request fields:
| Field | Required or default | Meaning |
| --- | --- | --- |
| `kind` | required | `employment`, `mandate`, or `specific_work` |
| `amounts` | required | List of 1 or 12 monthly gross amounts; one amount repeats for every month |
| `year` | last available year | Tax year |
| `from_net` | `false` | Interpret `amounts` as net and calculate gross |
| `commuting` | `false` | Use commuting costs |
| `reduction` | `"300"` | Monthly tax reduction |
| `low_rate_only` | `false` | Use only the lower tax rate |
| `author_percent` | `"0"` | Percentage of author's costs |
| `relief_months` | `0` | Number of initial relief months |
| `savings` | `null` | `null` or an object with required `plan` (`ppk` or `ppe`), `employee_percent`, and `employer_percent` |
| `labour_fund` | `true` | Include Labour Fund contributions |
| `insurance` | `full` | `full`, `health_only`, or `student`; not allowed for `specific_work` |
| `sickness` | `true` | Include sickness insurance; not allowed for `specific_work` |
`labour_fund` is also not allowed for `specific_work`. Unknown fields and missing required fields are errors.
The response contains `kind`, `year`, `months`, `total`, and `settlement`. `months` has 12 objects. Each month and `total` has `gross`, `pension`, `disability`, `sickness`, `health`, `tax`, `net`, `employer_cost`, `exempt`, `author_costs`, `other_costs`, `employee_savings`, and `employer_savings`. `total` is the annual sum. `settlement` has `income`, `tax_due`, `advances`, and `difference`; positive `difference` is an amount due and negative is a refund.
```bash
curl -sS -X POST http://127.0.0.1:8660/v1/contract \
  -H 'Content-Type: application/json' \
  -d '{"kind":"employment","amounts":[8000],"year":2027}'
```
Response (shortened: the actual `months` array has 12 objects; the first object is shown, while `total` and `settlement` are copied from the same response): `{"kind": "employment", "year": 2027, "months": [{"gross": "8000.00", "pension": "780.80", "disability": "120.00", "sickness": "196.00", "health": "621.29", "tax": "498.00", "net": "5783.91", "employer_cost": "9638.40", "exempt": "0.00", "author_costs": "0.00", "other_costs": "250.00", "employee_savings": "0.00", "employer_savings": "0.00"}], "total": {"gross": "96000.00", "pension": "9369.60", "disability": "1440.00", "sickness": "2352.00", "health": "7455.48", "tax": "5976.00", "net": "69406.92", "employer_cost": "115660.80", "exempt": "0.00", "author_costs": "0.00", "other_costs": "3000.00", "employee_savings": "0.00", "employer_savings": "0.00"}, "settlement": {"income": "79838.00", "tax_due": "5981.00", "advances": "5976.00", "difference": "5.00"}}`
## POST /v1/business
Calculates both tax forms for one or 12 monthly revenues without VAT.
| Field | Required or default | Meaning |
| --- | --- | --- |
| `amounts` | required | List of 1 or 12 monthly revenues without VAT |
| `year` | last available year | Tax year |
| `from_net` | `false` | Interpret the single amount as average monthly net and calculate revenue separately for each form |
| `costs` | `"0"` | Monthly business costs without VAT |
| `social` | `full` | `full`, `preferential`, or `start_relief` |
| `labour_fund` | `true` | Include Labour Fund contributions for `full` |
The response has `year`, `social`, `scale`, and `flat`. Each form has `year` and `month` objects with `revenue`, `costs`, `social`, `health`, `tax`, and `net`. `month` values are the annual values divided by 12.
```bash
curl -sS -X POST http://127.0.0.1:8660/v1/business \
  -H 'Content-Type: application/json' \
  -d '{"amounts":[15000],"year":2027,"costs":1000}'
```
Response: `{"year": 2027, "social": "full", "scale": {"year": {"revenue": "180000.00", "costs": "12000.00", "social": "24625.80", "health": "12903.72", "tax": "18280.00", "net": "112190.48"}, "month": {"revenue": "15000.00", "costs": "1000.00", "social": "2052.15", "health": "1075.31", "tax": "1523.33", "net": "9349.21"}}, "flat": {"year": {"revenue": "180000.00", "costs": "12000.00", "social": "24625.80", "health": "7025.28", "tax": "25906.00", "net": "110442.92"}, "month": {"revenue": "15000.00", "costs": "1000.00", "social": "2052.15", "health": "585.44", "tax": "2158.83", "net": "9203.58"}}}`
## POST /v1/vat
| Field | Required or default | Meaning |
| --- | --- | --- |
| `amount` | required | Amount to convert |
| `rate` | `23` | Integer VAT rate: `23`, `8`, `5`, or `0` |
| `from_gross` | `false` | Remove VAT from a gross amount instead of adding it |
The response contains `net`, `vat`, `gross`, and integer `rate`.
```bash
curl -sS -X POST http://127.0.0.1:8660/v1/vat \
  -H 'Content-Type: application/json' \
  -d '{"amount":100}'
```
Response: `{"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23}`
## Errors
Errors have the form `{"error": {"code": "...", "message": "..."}}`.
| Status | Code | Meaning |
| --- | --- | --- |
| 400 | `bad_request` | Empty or malformed JSON, a number with an extreme exponent, such as `1e9999999999999999999`, a non-object body, invalid `Content-Length`, or a request validation error |
| 404 | `not_found` | Unknown address |
| 405 | `method_not_allowed` | Known address with the wrong method; the `Allow` header lists the required method |
| 413 | `too_large` | Declared body larger than 65536 bytes; the body is not read |
| 422 | `invalid_value` | An existing calculation `ValueError`; its message is returned unchanged |
