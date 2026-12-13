import os
from urllib.parse import urlsplit

import requests


TEST_TARGET_HOST = os.environ.get(
    "VENDORHUB_TEST_HOST", "127.0.0.1"
)
TEST_TARGET_PORT = 8001

REQUEST_TIMEOUT = (2, 3)
MAX_RESPONSE_SIZE = 32 * 1024


class DocumentFetchError(Exception):
    """Raised when a document cannot be safely retrieved."""


def validate_test_target(url: str) -> bool:
    """Allow URLs pointing only to the controlled local test service."""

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


def fetch_document(url: str) -> dict:
    """Retrieve content exclusively from the controlled test service."""

    if not validate_test_target(url):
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
                raise DocumentFetchError(
                    "Redirect responses are not permitted."
                )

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

            return {
                "status_code": response.status_code,
                "content_type": response.headers.get(
                    "Content-Type", ""
                ),
                "content": bytes(content).decode(
                    encoding,
                    errors="replace",
                ),
            }

    except requests.RequestException as error:
        raise DocumentFetchError(
            f"Document retrieval failed: {error}"
        ) from error

    finally:
        session.close()
