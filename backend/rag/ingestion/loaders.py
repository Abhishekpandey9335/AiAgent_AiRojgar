"""Data sources -> plain text: PDF, DOCX, TXT/MD/CSV, images and web pages."""
import io
import ipaddress
import socket
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from docx import Document as Docx
from pypdf import PdfReader

from .. import llm

MAX_BYTES = 3 * 1024 * 1024
TEXT_TYPES = (".txt", ".md", ".csv", ".json")
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def load_bytes(name, data):
    """Returns (text, kind). Raises ValueError with a message for the user."""
    lower = name.lower()
    suffix = lower[lower.rfind("."):] if "." in lower else ""
    if suffix in IMAGE_TYPES:
        return llm.read_image(data, IMAGE_TYPES[suffix])[:20000], "image"
    try:
        if suffix == ".pdf":
            text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages[:20])
        elif suffix == ".docx":
            doc = Docx(io.BytesIO(data))
            cells = [c.text for t in doc.tables for row in t.rows for c in row.cells]
            text = "\n".join([p.text for p in doc.paragraphs] + cells)
        elif suffix in TEXT_TYPES:
            text = data.decode("utf-8", "ignore")
        else:
            raise ValueError("Supported files: PDF, DOCX, TXT, MD, CSV, PNG, JPG, WEBP.")
    except ValueError:
        raise
    except Exception:
        raise ValueError("This file could not be read. Try another copy.")
    if len(text.strip()) < 20:
        raise ValueError("No text found. For a scanned page, upload it as an image.")
    return text[:60000], "document"


class _PageText(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer"}

    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in self.SKIP

    def handle_endtag(self, tag):
        self.hidden -= tag in self.SKIP and self.hidden > 0

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.parts.append(data.strip())


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check_public_url(url):
    """Blocks localhost and private networks, so a link cannot reach the server's internals."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        raise ValueError("Please give a normal http or https link.")
    try:
        addresses = socket.getaddrinfo(parts.hostname, parts.port or 443)
    except (OSError, ValueError):
        raise ValueError("This website could not be found.")
    if not all(ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError("This link points to a private address and cannot be opened.")


def load_url(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    for _ in range(4):
        check_public_url(url)
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "AiRojgarBot/1.0"})
            with opener.open(request, timeout=10) as response:
                kind = response.headers.get_content_type()
                body = response.read(MAX_BYTES + 1)[:MAX_BYTES]
                charset = response.headers.get_content_charset() or "utf-8"
            break
        except urllib.error.HTTPError as error:
            location = error.headers.get("Location")
            if error.code in (301, 302, 303, 307, 308) and location:
                url = urljoin(url, location)
                continue
            raise ValueError(f"The website returned error {error.code}.")
        except (OSError, ValueError):
            raise ValueError("This website could not be opened.")
    else:
        raise ValueError("Too many redirects.")
    if kind == "application/pdf":
        return load_bytes("page.pdf", body)[0]
    if not kind.startswith("text/"):
        raise ValueError("Only web pages, text files and PDFs can be read from a link.")
    text = body.decode(charset, "ignore")
    if kind == "text/html":
        parser = _PageText()
        parser.feed(text)
        text = "\n".join(parser.parts)
    if len(text.strip()) < 100:
        raise ValueError("This page has no readable text (it probably needs JavaScript). Upload a screenshot instead.")
    return text[:60000]
