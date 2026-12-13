
# VendorHub – SSRF Demonstration Lab

A controlled web application security laboratory demonstrating **Server-Side Request Forgery (SSRF)** through a document retrieval workflow.

VendorHub provides a practical environment for understanding how user-controlled URLs, HTTP redirects, and insufficient destination validation can introduce SSRF vulnerabilities.

The project was developed using Python and Flask, with Burp Suite Community Edition used to intercept, inspect, and modify HTTP requests during testing.

> **Educational use only:** VendorHub intentionally includes a controlled vulnerable implementation. It is designed for local security training and must not be exposed to unrestricted networks.

---

## Project Overview

VendorHub simulates a document management portal where authenticated users can retrieve documents from a URL.

The laboratory demonstrates how an application that validates an initial URL but inadequately handles redirects can make unintended server-side requests.

The demonstration uses synthetic services running locally. No real third-party systems are required.

## Key Features

- User authentication and session management.
- Document submission and retrieval.
- SQLite document storage.
- Controlled SSRF redirect demonstration.
- Burp Suite HTTP interception and request manipulation.
- Lab completion tracking.
- Lab reset functionality.
- CSRF protection.
- Separate secure document-fetching implementation for redirect-rejection testing.
- Synthetic internal services for controlled demonstrations.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend implementation |
| Flask | Web application framework |
| SQLite | Database |
| Flask-WTF | CSRF protection |
| Requests | HTTP requests |
| HTML, CSS, JavaScript | Frontend |
| Burp Suite Community Edition | Security testing |
| Parrot OS | Development and testing environment |

## Project Architecture

The local laboratory uses three services:

| Service | Address | Purpose |
|---|---|---|
| VendorHub | `127.0.0.1:5000` | Main application |
| Initial test service | `127.0.0.1:8001` | Synthetic document source |
| Restricted test service | `127.0.0.1:8002` | Controlled redirect destination |

### Main Components

- `app.py` – Flask application and routes.
- `run_lab.py` – Starts the application and controlled test services.
- `modules/auth.py` – Authentication logic.
- `modules/document_fetcher_vulnerable.py` – Controlled vulnerable training implementation used by the live application.
- `modules/document_fetcher.py` – Separate secure implementation that rejects redirects.
- `modules/test_service.py` – Initial synthetic document service.
- `modules/restricted_test_service.py` – Restricted synthetic destination.
- `database/` – Database schema and persistence logic.
- `templates/` – HTML templates.
- `static/` – CSS and JavaScript assets.
- `evidence/` – Security testing screenshots.
- `reports/` – Technical documentation.

## Installation and Setup

### Requirements

- Python 3.10 or later.
- Git.
- Linux, macOS, or Windows.
- Burp Suite Community Edition (recommended for reproducing the security demonstration).

### 1. Clone the repository

After publication, clone the repository using its actual GitHub URL:

```bash
git clone https://github.com/iamalex-geoege/VendorHub-SSRF.git
cd VendorHub-SSRF
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the application secret

The Flask application requires `VENDORHUB_SECRET_KEY`.

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set it in your environment:

```bash
export VENDORHUB_SECRET_KEY="YOUR_GENERATED_SECRET"
```

Do not commit your actual secret key to GitHub.

### 5. Start the laboratory

```bash
python run_lab.py
```

The runner starts the application and both controlled test services.

When startup completes, access:

```text
http://127.0.0.1:5000
```

Keep the terminal running while using the laboratory. Press `Ctrl+C` to stop all services.

**Database note:** The database setup procedure must be confirmed against the repository's actual initialization code before a fresh-install procedure is documented.

## Demonstration Account

No public login credentials are included in this repository.

A dedicated, non-privileged demonstration account should be configured and tested before credentials are distributed for evaluation.

Never reuse personal or administrative credentials.

## SSRF Demonstration

### Objective

Demonstrate how redirect handling can create an SSRF condition in a controlled environment.

### Testing Procedure

1. Start VendorHub and its test services.
2. Sign in to the application using an authorized lab account.
3. Open the document retrieval dashboard.
4. Submit a normal document URL:

```text
http://127.0.0.1:8001/document
```

5. Open Burp Suite.
6. Intercept the document-fetch request.
7. Send the request to Repeater.
8. Modify the document URL to:

```text
http://127.0.0.1:8001/redirect
```

9. Send the modified request.
10. Inspect the HTTP response.
11. Return to VendorHub and verify the lab completion notification.

The controlled redirect leads to the synthetic service at:

```text
http://127.0.0.1:8002/document
```

This demonstration is limited to the local laboratory.

## Security Testing Results

The final local testing session covered the following cases:

| Test | Result |
|---|---|
| Normal document retrieval | PASS |
| Controlled SSRF redirect | PASS |
| Unapproved URL rejection | PASS |
| Secure fetcher redirect rejection | PASS |
| Unauthenticated dashboard access | PASS |
| Unauthenticated lab-status access | PASS |
| Logout and session termination | PASS |
| Lab reset | PASS |

The separate secure fetcher was tested independently. It is not the fetcher used by the live vulnerable training route.

See the full technical report for methodology, observed results, evidence, and implementation details.

## Evidence

Twelve screenshots from the final testing session are stored in:

```text
evidence/
```

The evidence includes:

- Login and authenticated dashboard.
- Normal document retrieval.
- Original and modified Burp requests.
- Successful SSRF response.
- Lab completion notification.
- Unapproved URL rejection.
- Secure fetcher redirect rejection.
- Authentication enforcement.
- Logout verification.
- Lab reset verification.

## Documentation

The project includes two primary documentation resources:

**Technical report (PDF):**

`reports/VendorHub-SSRF-Technical-Report-With-Evidence.pdf`

**Technical report (Markdown):**

`reports/VendorHub-SSRF-Technical-Report.md`

The PDF contains the technical report and screenshot evidence appendix.

## Security Considerations

VendorHub is an educational security project, not a production document retrieval service.

The vulnerable training implementation must not be exposed to arbitrary external destinations.

Before any public deployment, the environment must be isolated with:

- Strict destination allowlisting.
- Redirect destination validation.
- Outbound network restrictions.
- Protection against access to cloud metadata services.
- HTTPS and secure cookie configuration.
- Rate limiting and resource limits.
- Dedicated demonstration accounts.
- Isolated lab state for each evaluator.
- Appropriate administrative access controls.

A public deployment must use a separate, hardened environment rather than exposing the current local development setup directly.

## Author

**Eya George Ibezimako**

GitHub: [iamalex-geoege](https://github.com/iamalex-geoege)

## Disclaimer

This project was developed strictly for educational purposes, cybersecurity training, and authorized security testing.

Do not use the techniques demonstrated in this laboratory against systems without explicit authorization.

---

**Project:** VendorHub SSRF Demonstration Lab
**Assessment:** Local controlled security testing
**Status:** Local testing completed; public deployment preparation pending.
