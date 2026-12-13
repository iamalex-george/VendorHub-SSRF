import os
from urllib.parse import urlsplit, urljoin

import requests


TEST_TARGET_HOST = os.environ.get(
    "VENDORHUB_TEST_HOST", "127.0.0.1"
)
TEST_TARGET_PORT = 8001

RESTRICTED_TARGET_HOST = os.environ.get(
    "VENDORHUB_RESTRICTED_HOST", "127.0.0.1"
)
RESTRICTED_TARGET_PORT = 8002

APPROVED_REDIRECT_URL = (
    f"http://{RESTRICTED_TARGET_HOST}:"
    f"{RESTRICTED_TARGET_PORT}/document"
)

REQUEST_TIMEOUT = (2, 3)
MAX_RESPONSE_SIZE = 32 * 1024


class DocumentFetchError(Exception):
    """Raised when document retrieval fails."""


def validate_initial_url(url: str) -> bool:
    """Validate the initial URL against the controlled test service."""

    if not isinstance(url, str) or not url:
        return False

    try:
        parsed = urlsplit(url)

        return (
            parsed.scheme == "http"
            and parsed.hostname == TEST_TARGET_HOST
            and parsed.port == TEST_TARGET_PORT
            and parsed.username is None
            and parsed.password is None
        )

    except ValueError:
        return False


def read_response(response) -> str:
    """Read a response while enforcing the configured size limit."""

    response.raise_for_status()

    content = bytearray()

    for chunk in response.iter_content(chunk_size=4096):
        if not chunk:
            continue

        content.extend(chunk)

        if len(content) > MAX_RESPONSE_SIZE:
            raise DocumentFetchError(
                "Document exceeds the 32 KB response limit."
            )

    encoding = response.encoding or "utf-8"

    return bytes(content).decode(encoding, errors="replace")


def fetch_document(url: str) -> dict:
    """
    Controlled vulnerable training implementation.

    The initial URL is validated against port 8001.
    A redirect is followed only when it points to the
    explicitly approved synthetic service on port 8002.

    This demonstrates redirect-validation failure without
    permitting arbitrary network destinations.
    """

    if not validate_initial_url(url):
        raise DocumentFetchError(
            "URL is outside the controlled test-service boundary."
        )

    session = requests.Session()
    session.trust_env = False

    try:
        with session.get(
            url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
            stream=True,
        ) as response:

            if response.is_redirect:
                location = response.headers.get("Location")

                if not location:
                    raise DocumentFetchError(
                        "Redirect response has no Location header."
                    )

                redirect_url = urljoin(url, location)

                if redirect_url != APPROVED_REDIRECT_URL:
                    raise DocumentFetchError(
                        "Redirect destination is not approved."
                    )

                with session.get(
                    redirect_url,
                    timeout=REQUEST_TIMEOUT,
                    allow_redirects=False,
                    stream=True,
                ) as redirected_response:

                    if redirected_response.is_redirect:
                        raise DocumentFetchError(
                            "Additional redirects are not permitted."
                        )

                    content = read_response(redirected_response)

                    return {
                        "status_code": redirected_response.status_code,
                        "content_type": redirected_response.headers.get(
                            "Content-Type", ""
                        ),
                        "content": content,
                        "final_url": redirected_response.url,
                        "redirect_count": 1,
                    }

            content = read_response(response)

            return {
                "status_code": response.status_code,
                "content_type": response.headers.get(
                    "Content-Type", ""
                ),
                "content": content,
                "final_url": response.url,
                "redirect_count": 0,
            }

    except requests.RequestException as error:
        raise DocumentFetchError(
            f"Document retrieval failed: {error}"
        ) from error

    finally:
        session.close()
