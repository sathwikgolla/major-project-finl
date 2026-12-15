# Local Django integration

Session authentication and CSRF apply. GET /login/ for the CSRF cookie and form, POST username, password and csrfmiddlewaretoken, then use the renewed cookie value as X-CSRFToken on same-origin writes. Staff use /serviceproviderlogin/. Include the session cookie. No API keys, third-party systems or public model endpoint are configured.

| Method and URL | Body and result |
|---|---|
| POST /api/predict/ | JSON object below. Returns id, version, experimental_score, category, predicted_fraud, unusual, action and status |
| POST /api/batch/ | JSON array of 1–50 objects. Returns count, flagged and results |
| GET /api/status/1/ | Substitute prediction id. Owner or staff only |
| GET /api/health/ | Readiness and active version for authenticated users |
| POST /api/csv/ | Staff multipart field file. UTF-8 .csv, header row, no Label. Returns CSV with 1-based row and server-generated results, X-Processed and X-Flagged headers |

Minimal example for local validation only

~~~json
{"Order_ID":"demo-42","PDate":"2022-04-30","Qty":1,"Amount":"406.00","currency":"INR","Category":"kurta","payment_by":"Credit Card","ship_country":"IN","Fulfilment":"Merchant","Sales_Channel":"Amazon.in","ship_service_level":"Standard"}
~~~

Optional strings are Status, Style, SKU, PSize, ASIN, ship_city, ship_state, ship_postal_code. Keys tolerate case, surrounding spaces and hyphens. No extra or duplicate keys. Use ISO dates or MM-DD-YY from 2000 through today. Positive integer quantity up to 1,000 and INR amount up to 10,000,000 with at most two decimals. Two-letter country. Printable strings up to 120 characters. Unknown categories and out-of-range observations can escalate to review. Identical normalized submissions by the same principal return the existing record, including after version changes.

512 KiB payload/file limit and 50-row cap. Validation precedes writes. Each stored prediction is atomic. Retry identical data after partial infrastructure failure. Public results omit explanations and internal parameters. Expect 400 invalid input, 403 missing credentials or CSRF, 404 inaccessible status, 405 wrong method, 429 throttled, 503 unavailable model. The local cache enforces 60 API requests per IP per minute across endpoints. Use shared rate controls before scaling.
