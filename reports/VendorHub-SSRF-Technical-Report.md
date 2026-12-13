# VendorHub SSRF Lab
## Technical Report

**Project:** VendorHub – Server-Side Request Forgery (SSRF) Demonstration Lab  
**Project Type:** Web Application Security / Vulnerability Demonstration  
**Environment:** Parrot OS  
**Testing Tools:** Burp Suite Community Edition, Python, Flask, SQLite  
**Testing Date:** 11–12 December 2026  
**Status:** Local testing completed

---

## 1. Executive Summary

VendorHub is a deliberately vulnerable web application developed to demonstrate Server-Side Request Forgery (SSRF) through a controlled document retrieval workflow.

The application allows authenticated users to submit document URLs for server-side retrieval. The training scenario demonstrates how an insufficiently restrictive redirect-handling policy can allow a server-side request to reach an unintended internal service.

Burp Suite Community Edition was used to intercept, inspect, modify and replay HTTP requests during the security assessment.

The assessment successfully demonstrated the controlled SSRF behavior and verified several security controls, including URL boundary validation, redirect rejection in a separate secure fetcher implementation, authentication enforcement, session termination and lab reset functionality.

The application uses synthetic local services for the demonstration. No real third-party or production systems were targeted.

## 2. Project Objectives

The objectives were to:

1. Develop a functional document management application.
2. Demonstrate an SSRF vulnerability through server-side document retrieval.
3. Provide a controlled internal redirect scenario.
4. Use Burp Suite to inspect and manipulate HTTP requests.
5. Implement authentication and session management.
6. demonstrate URL validation and redirect rejection controls.
7. Verify logout and lab-reset functionality.
8. Document the testing process with reproducible evidence.

## 3. Project Scope

The assessment was restricted to the local VendorHub environment.

The application and its controlled test services use the following loopback addresses:

| Component | Address | Purpose |
|---|---|---|
| VendorHub application | 127.0.0.1:5000 | Main web application |
| Initial test service | 127.0.0.1:8001 | Synthetic document source |
| Restricted test service | 127.0.0.1:8002 | Controlled redirect destination |

The application was tested locally. This report does not claim that the application has undergone production deployment or external penetration testing.

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application and service implementation |
| Flask | Web application framework |
| SQLite | Application database |
| Flask-WTF | CSRF protection |
| Requests | HTTP document retrieval |
| Burp Suite Community Edition | HTTP interception and security testing |
| Parrot OS | Testing environment |
| HTML, CSS and JavaScript | User interface |

## 5. System Architecture

VendorHub consists of three principal runtime components.

### 5.1 Main Application

The Flask application handles:

- User authentication.
- Dashboard access.
- Document submission.
- Document retrieval.
- Document storage.
- Lab status management.
- Logout and lab reset operations.

### 5.2 Initial Test Service

The initial service listens on port 8001 and provides a synthetic document endpoint.

The normal retrieval test used:

`http://127.0.0.1:8001/document`

The service returned synthetic training content identified as `VH-TEST-001`.

### 5.3 Restricted Test Service

The restricted service listens on port 8002 and provides a second synthetic document.

The redirect demonstration uses this service to illustrate the consequences of inadequate redirect validation.

### 5.4 Database

SQLite stores user accounts, retrieved documents and lab state.

The application database includes:

- `users`
- `documents`
- `lab_state`

## 6. SSRF Vulnerability Demonstration

### 6.1 Vulnerability Overview

Server-Side Request Forgery occurs when an application makes server-side requests to destinations influenced by user input without sufficient destination validation.

In VendorHub, authenticated users can submit a document URL. The application retrieves the requested content from the server side.

The training scenario demonstrates how redirect handling can create an SSRF condition even when the initial URL is restricted.

### 6.2 Controlled Exploitation Procedure

The demonstration followed these steps:

1. Access the VendorHub login page.
2. Authenticate using the existing training account.
3. Open the document retrieval dashboard.
4. Submit a normal document URL.
5. Intercept the HTTP request using Burp Suite.
6. Send the original request to Burp Repeater.
7. Modify the document URL to the controlled `/redirect` endpoint.
8. Send the modified request.
9. Observe the server-side redirect to the restricted synthetic service.
10. Verify the successful lab completion notification.

The controlled redirect destination was:

`http://127.0.0.1:8002/document`

The application returned a successful lab completion result.

### 6.3 Burp Suite Usage

Burp Suite Community Edition was used to:

- Capture the original document-fetch request.
- Inspect the HTTP method, headers and request body.
- Identify the document URL parameter.
- Modify the submitted URL.
- Replay the request through Repeater.
- Inspect the resulting HTTP response.

The testing demonstrated how an intercepted request can be modified to evaluate server-side URL handling.

## 7. Security Controls and Negative Testing

The following security tests were performed.

| Test | Expected behaviour | Observed result | Status |
|---|---|---|---|
| Normal document retrieval | Retrieve synthetic document | Successful retrieval | PASS |
| Controlled SSRF redirect | Demonstrate redirect behaviour | Lab solved successfully | PASS |
| Unapproved URL | Reject destination outside approved boundary | Rejected with validation message | PASS |
| Secure fetcher redirect test | Reject redirect response | Redirect rejected | PASS |
| Unauthenticated dashboard access | Redirect to login | HTTP 302 to `/login` | PASS |
| Unauthenticated lab-status access | Redirect to login | HTTP 302 to `/login` | PASS |
| Logout | Terminate authenticated session | Login page displayed | PASS |
| Lab reset | Return lab to unsolved state | Reset confirmed | PASS |

### 7.1 URL Boundary Validation

A request using:

`http://127.0.0.1:8003/document`

was rejected.

The application displayed:

"URL is outside the controlled test-service boundary."

This verified the initial URL boundary validation.

### 7.2 Secure Fetcher Redirect Rejection

The separate secure implementation was tested directly against:

`http://127.0.0.1:8001/redirect`

The observed result was:

`EXPECTED: Redirect rejected.`

`Reason: Redirect responses are not permitted.`

This demonstrates that the separate secure fetcher rejects redirect responses.

**Implementation distinction:** The live training route imports the controlled vulnerable fetcher. The secure fetcher is a separate implementation and was tested independently. It must not be interpreted as protecting the live vulnerable route.

### 7.3 Authentication Enforcement

Unauthenticated requests to the following routes were tested:

- `/dashboard`
- `/lab/status`

Both returned HTTP 302 and redirected to `/login`.

### 7.4 Session Termination

The logout function was tested through the browser.

After logout, the application displayed a confirmation message and returned to the login page. A subsequent attempt to access the dashboard was redirected to `/login`.

### 7.5 Lab Reset

The lab reset functionality was tested after the successful exploitation demonstration.

The final database verification returned:

- `solved = 0`
- `reset_count = 36`
- `solved_at = None`
- Saved document count = 1

This confirmed that the lab was reset without deleting the existing saved document.

## 8. Evidence Register

The following screenshots were captured during the final testing session.

| Evidence ID | Filename | Description |
|---|---|---|
| EV-01 | EV-01-Login-Page.png | Application login page |
| EV-02 | EV-02-Authenticated-Dashboard.png | Authenticated dashboard |
| EV-03 | EV-03-Normal-Document-Retrieval.png | Successful normal retrieval |
| EV-04 | EV-04-Burp-Original-Request.png | Original intercepted request |
| EV-05 | EV-05-Burp-Modified-SSRF-Request.png | Modified SSRF request |
| EV-06 | EV-06-Burp-SSRF-Success-Response.png | Successful Burp response |
| EV-07 | EV-07-SSRF-Lab-Solved-Confirmation.png | Lab completion confirmation |
| EV-08 | EV-08-Negative-Test-Unapproved-URL.png | Rejected unapproved URL |
| EV-09 | EV-09-Secure-Fetcher-Redirect-Rejection.png | Secure fetcher redirect rejection |
| EV-10 | EV-10-Unauthenticated-Access-Control.png | Authentication enforcement |
| EV-11 | EV-11-Logout-Session-Termination.png | Logout verification |
| EV-12 | EV-12-Lab-Reset-Verification.png | Lab reset confirmation |

All evidence files are maintained in the project's `evidence/` directory.

## 9. Security Limitations

The current implementation is an educational demonstration, not a production-ready document retrieval platform.

Important limitations include:

1. The live training route intentionally uses a vulnerable fetcher.
2. The controlled redirect destination is a loopback service.
3. The current test environment is local and has not been independently assessed after public deployment.
4. The development server is not suitable for production hosting.
5. Production deployment requires additional network isolation and security controls.

## 10. Recommendations

The following controls are recommended for a production implementation:

- Enforce strict destination allowlisting.
- Validate every redirect destination independently.
- Disable redirects unless explicitly required.
- Resolve hostnames and validate resulting IP addresses.
- Block loopback, private, link-local and other restricted address ranges.
- Apply outbound network firewall restrictions.
- Use connection and response-size limits.
- Disable unnecessary proxy environment inheritance.
- Protect session cookies with HTTPS and secure cookie settings.
- Maintain CSRF protection on state-changing requests.
- Apply appropriate rate limiting and audit logging.
- Isolate the intentionally vulnerable training environment from production infrastructure.

For public educational deployment, the vulnerable exercise must be isolated so that it cannot reach arbitrary internal or external network destinations.

## 11. Conclusion

VendorHub successfully demonstrated a controlled Server-Side Request Forgery scenario through a document retrieval workflow.

Burp Suite was used to inspect and modify HTTP requests, and the controlled redirect demonstration successfully triggered the lab completion state.

Negative testing also verified initial URL boundary validation, rejection of redirects by the separate secure fetcher, authentication enforcement, logout behaviour and lab reset functionality.

The final database verification confirmed that the lab returned to its unsolved state while preserving the existing saved document.

The project provides a practical demonstration of SSRF mechanics, HTTP request analysis and the importance of secure URL and redirect validation.

---

**Project:** VendorHub SSRF Lab  
**Document:** Technical Report  
**Assessment environment:** Local controlled laboratory  
**Final testing status:** Completed  
**Evidence:** 12 screenshots
