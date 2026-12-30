# tests/providers/proxy_support.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""A loopback network for the proxy tests (issue #113): an authority, a proxy, a source.

Everything listens on 127.0.0.1, so a test that uses it carries ``LOOPBACK_ONLY``
(pytest-socket then refuses every other address):

- :class:`Authority` is a certificate authority made for one test with
  ``cryptography``. It signs a source's certificate for the host names a provider
  declares, and :meth:`Authority.client_context` is the transport's
  ``ssl_context``, so the source's certificate is checked as a real one is. Its
  keys live only in the test's temporary directory.
- :class:`Source` is a TLS server standing for every host a provider declares. It
  reads each request (its line, its header names and its body), keeps what a test
  may look at, and answers with what a callable returns.
- :class:`Proxy` is a ``CONNECT`` proxy. It records each request line and nothing
  else (never a header's value), answers 405 to anything but ``CONNECT``, 407 to
  a request without the credential it expects, 403 to a host it does not route,
  and otherwise opens a tunnel to the source and relays bytes both ways. It can
  speak TLS itself, for an ``https://`` proxy.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hmac
import ipaddress
import select
import socket
import ssl
import threading
from dataclasses import dataclass
from http import HTTPStatus
from typing import TYPE_CHECKING, Final, Self

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

__all__ = [
    "LOOPBACK",
    "Answer",
    "Authority",
    "Proxy",
    "Received",
    "Source",
]

#: The one address the network listens on.
LOOPBACK: Final = "127.0.0.1"
_TIMEOUT: Final = 5.0
_CHUNK: Final = 65_536
_MAX_HEAD: Final = 65_536
_PEM: Final = serialization.Encoding.PEM

#: What a source answers: a status, extra headers and a body.
type Answer = tuple[int, tuple[tuple[str, str], ...], bytes]


@dataclass(frozen=True)
class Received:
    """One request a source read: its line's parts, its header names and its body."""

    method: str
    target: str
    host: str
    header_names: tuple[str, ...]
    body: bytes


def _subject(common_name: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])


def _is_address(name: str) -> bool:
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return False
    return True


def _usage(*, authority: bool) -> x509.KeyUsage:
    return x509.KeyUsage(
        digital_signature=True,
        content_commitment=False,
        key_encipherment=False,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=authority,
        crl_sign=authority,
        encipher_only=False,
        decipher_only=False,
    )


class Authority:
    """A certificate authority made for one test, and the certificates it signs."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self._key = ec.generate_private_key(ec.SECP256R1())
        self._name = _subject("pyeconomics test authority")
        now = dt.datetime.now(dt.UTC)
        public = self._key.public_key()
        self._certificate = (
            x509.CertificateBuilder()
            .subject_name(self._name)
            .issuer_name(self._name)
            .public_key(public)
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(hours=1))
            .not_valid_after(now + dt.timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(_usage(authority=True), critical=True)
            .add_extension(
                x509.SubjectKeyIdentifier.from_public_key(public), critical=False
            )
            .sign(self._key, hashes.SHA256())
        )
        self._issued = 0

    def client_context(self) -> ssl.SSLContext:
        """Return a client context that trusts this authority alone."""
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(
            cadata=self._certificate.public_bytes(_PEM).decode("ascii")
        )
        return context

    def server_context(self, *names: str) -> ssl.SSLContext:
        """Return a server context with a certificate for these names, signed here."""
        key = ec.generate_private_key(ec.SECP256R1())
        now = dt.datetime.now(dt.UTC)
        alternatives: list[x509.GeneralName] = [
            x509.IPAddress(ipaddress.ip_address(name))
            if _is_address(name)
            else x509.DNSName(name)
            for name in names
        ]
        certificate = (
            x509.CertificateBuilder()
            .subject_name(_subject(names[0]))
            .issuer_name(self._name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(hours=1))
            .not_valid_after(now + dt.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName(alternatives), critical=False)
            .add_extension(
                x509.BasicConstraints(ca=False, path_length=None), critical=True
            )
            .add_extension(_usage(authority=False), critical=True)
            .add_extension(
                x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False
            )
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(
                    self._key.public_key()
                ),
                critical=False,
            )
            .add_extension(
                x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
                critical=False,
            )
            .sign(self._key, hashes.SHA256())
        )
        self._issued += 1
        chain = self.directory / f"server-{self._issued}.pem"
        private = self.directory / f"server-{self._issued}-key.pem"
        chain.write_bytes(
            certificate.public_bytes(_PEM) + self._certificate.public_bytes(_PEM)
        )
        private.write_bytes(
            key.private_bytes(
                _PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(chain, private)
        return context


def _read_head(connection: socket.socket) -> tuple[str, dict[str, str], bytes] | None:
    """Read a request's line and headers; return them and what followed."""
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = connection.recv(_CHUNK)
        if not chunk or len(data) > _MAX_HEAD:
            return None
        data += chunk
    head, _, rest = data.partition(b"\r\n\r\n")
    line, *fields = head.decode("latin-1").split("\r\n")
    headers = {}
    for field in fields:
        name, _, value = field.partition(":")
        headers[name.strip().lower()] = value.strip()
    return line, headers, rest


def _reply(
    connection: socket.socket,
    status: int,
    headers: tuple[tuple[str, str], ...] = (),
    body: bytes = b"",
) -> None:
    phrase = HTTPStatus(status).phrase if status in HTTPStatus else "Status"
    lines = [f"HTTP/1.1 {status} {phrase}", f"Content-Length: {len(body)}"]
    lines += [f"{name}: {value}" for name, value in headers]
    connection.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1") + body)


def _forward(source: socket.socket, sink: socket.socket) -> bool:
    """Copy what has arrived, without waiting for more; return False at the end.

    It reads until nothing is left, because TLS can hold decrypted bytes that
    ``select`` does not see.
    """
    while True:
        source.settimeout(0)
        try:
            chunk = source.recv(_CHUNK)
        except (BlockingIOError, ssl.SSLWantReadError):
            return True
        finally:
            source.settimeout(_TIMEOUT)
        if not chunk:
            return False
        sink.sendall(chunk)


class _Server:
    """A loopback listener that serves each connection on a thread of its own."""

    def __init__(self, context: ssl.SSLContext | None) -> None:
        self._context = context
        self._listener = socket.create_server((LOOPBACK, 0))
        self._listener.settimeout(0.05)
        self.port: int = self._listener.getsockname()[1]
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._threads: list[threading.Thread] = []
        self._accepting = threading.Thread(target=self._accept, daemon=True)

    def __enter__(self) -> Self:
        self._accepting.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        self._accepting.join(timeout=_TIMEOUT)
        self._listener.close()
        with self._lock:
            threads = list(self._threads)
        for thread in threads:
            thread.join(timeout=_TIMEOUT)

    def _accept(self) -> None:
        while not self._stop.is_set():
            try:
                connection, _ = self._listener.accept()
            except OSError:  # the poll's timeout, or the listener closed
                continue
            thread = threading.Thread(
                target=self._serve, args=(connection,), daemon=True
            )
            with self._lock:
                self._threads.append(thread)
            thread.start()

    def _serve(self, raw: socket.socket) -> None:
        raw.settimeout(_TIMEOUT)
        connection = raw
        with contextlib.suppress(OSError):  # a peer that went away, or bad TLS
            if self._context is not None:
                connection = self._context.wrap_socket(raw, server_side=True)
            self.handle(connection)
        connection.close()
        raw.close()

    def handle(self, connection: socket.socket) -> None:
        """Serve one connection."""
        raise NotImplementedError


class Source(_Server):
    """A TLS source on loopback that answers each request with ``answer``'s result.

    It closes each connection after one answer (``Connection: close``), so every
    request through a proxy opens a tunnel of its own.
    """

    def __init__(
        self, context: ssl.SSLContext, answer: Callable[[Received], Answer]
    ) -> None:
        super().__init__(context)
        self._answer = answer
        #: Every request read, in order.
        self.received: list[Received] = []

    def handle(self, connection: socket.socket) -> None:
        """Read one request and answer it."""
        head = _read_head(connection)
        if head is None:
            return
        line, headers, body = head
        method, target, _version = line.split(" ", 2)
        length = int(headers.get("content-length", "0"))
        while len(body) < length:
            chunk = connection.recv(_CHUNK)
            if not chunk:
                break
            body += chunk
        received = Received(
            method, target, headers.get("host", ""), tuple(sorted(headers)), body
        )
        with self._lock:
            self.received.append(received)
        status, extra, payload = self._answer(received)
        _reply(connection, status, (*extra, ("Connection", "close")), payload)


class Proxy(_Server):
    """A CONNECT proxy on loopback that records request lines and nothing else.

    Parameters
    ----------
    routes
        The hosts it opens a tunnel to, on port 443, each to a loopback port.
    credential
        The ``Proxy-Authorization`` value it requires, or ``None`` for none.
    status
        A status to answer every ``CONNECT`` with instead of a tunnel.
    context
        A server context, for a proxy that speaks TLS itself.
    """

    def __init__(
        self,
        routes: Mapping[str, int],
        *,
        credential: str | None = None,
        status: int | None = None,
        context: ssl.SSLContext | None = None,
    ) -> None:
        super().__init__(context)
        self._routes = dict(routes)
        self._credential = credential
        self._status = status
        #: Each request line received, such as ``CONNECT host:443 HTTP/1.1``.
        self.lines: list[str] = []
        #: For each ``CONNECT`` checked, whether it carried the credential.
        self.authorized: list[bool] = []

    def handle(self, connection: socket.socket) -> None:
        """Answer one request: a tunnel, or a refusal."""
        head = _read_head(connection)
        if head is None:
            return
        line, headers, rest = head
        with self._lock:
            self.lines.append(line)
        method, target, _version = line.split(" ", 2)
        if method != "CONNECT":
            _reply(connection, 405)
            return
        if self._status is not None:
            _reply(connection, self._status)
            return
        if self._credential is not None:
            given = headers.get("proxy-authorization", "")
            granted = hmac.compare_digest(given.encode(), self._credential.encode())
            with self._lock:
                self.authorized.append(granted)
            if not granted:
                _reply(connection, 407, (("Proxy-Authenticate", 'Basic realm="test"'),))
                return
        host, _, port = target.rpartition(":")
        destination = self._routes.get(host) if port == "443" else None
        if destination is None:
            _reply(connection, 403)
            return
        with socket.create_connection((LOOPBACK, destination), timeout=_TIMEOUT) as up:
            connection.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            if rest:
                up.sendall(rest)
            self._relay(connection, up)

    @staticmethod
    def _relay(client: socket.socket, upstream: socket.socket) -> None:
        """Copy bytes both ways until either side ends, then end both.

        One thread does all of it. With an ``https://`` proxy the client's side is
        a TLS connection, which two threads may not use at once: a read during the
        other thread's write now and then reported an end, or an error, that had
        not happened, and the tunnel closed under the request (issue #531).
        """
        sinks = {client: upstream, upstream: client}
        with contextlib.suppress(OSError):
            while ready := select.select(list(sinks), [], [], _TIMEOUT)[0]:
                if not all(_forward(source, sinks[source]) for source in ready):
                    break
        for side in sinks:
            with contextlib.suppress(OSError):
                side.shutdown(socket.SHUT_RDWR)
