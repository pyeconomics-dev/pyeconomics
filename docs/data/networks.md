# Networks: proxies and browsers

pyeconomics fetches data over HTTPS from each source's own hosts. This page
covers the two places where the network between you and a source is not
direct: a proxy, which many offices put in front of the internet, and a
browser, where pyeconomics runs in Pyodide.

## Behind a proxy

pyeconomics reads the variables that curl, pip and most other tools read:

| Variable | Meaning |
|----------|---------|
| `HTTPS_PROXY` | The proxy for HTTPS requests. Every request pyeconomics sends is HTTPS. |
| `ALL_PROXY` | The proxy for every scheme, read when `HTTPS_PROXY` is not set. |
| `HTTP_PROXY` | The proxy for plain-HTTP requests, which pyeconomics never sends: on its own it routes nothing, as in curl, requests and urllib. |
| `NO_PROXY` | The hosts reached directly, not through the proxy (see below). |

Each variable is read in upper or lower case. Where both are set the lower-case
one wins, and a variable set to an empty value counts as unset: the rules of
Python's `urllib.request.getproxies_environment`. The operating system's own
proxy settings (the Windows registry, macOS's network preferences) are not read,
so set a variable even where your browser already finds the proxy.

A proxy's address is `http://` or `https://`, a host and a port. A bare
`host:port` reads as `http://`. SOCKS proxies are not supported.

```text
HTTPS_PROXY=http://proxy.corp.example:3128
NO_PROXY=localhost,.internal.example
```

The variables and the setting below are read at each request, so a change takes
effect at the next one, in a notebook too.

### What the proxy sees

pyeconomics asks the proxy to open a tunnel with `CONNECT` and runs TLS through
it to the source. The proxy sees the host and the port, never the path, the
query, a header or a key. TLS still ends at the source, whose certificate is
checked for the source's own name, so a proxy cannot pass another server off as
the source. A proxy that inspects TLS with a certificate authority of its own
works only when that authority is in your operating system's trust store, which
pyeconomics reads.

Each provider still reaches only the hosts it declares. A request for any other
host, or a redirect to one, is refused before a tunnel is opened, whatever the
proxy would allow.

### `NO_PROXY`

`NO_PROXY` lists names and domain suffixes separated by commas. A leading dot is
ignored, so `example.org` and `.example.org` both match `api.example.org`, and
`NO_PROXY=*` (the value `*` alone) sends every request directly. pyeconomics applies it with Python's
`urllib.request.proxy_bypass_environment`. Python does not read address ranges
(`10.0.0.0/8`) in it, so list host names.

### The `proxy` setting

Where no variable names a proxy, the `proxy` setting can, in `pyeconomics.toml`
or the `PYECONOMICS_PROXY` variable ({doc}`keys`). `NO_PROXY` applies to it too.

```toml
proxy = "proxy.corp.example:3128"
```

```python
>>> from pyeconomics.data import configure
>>> configure(proxy="proxy.corp.example:3128").proxy
'http://proxy.corp.example:3128'
```

The setting holds an address only. It refuses a user name or a password with a
`ConfigError` that names the setting and quotes nothing of the value.

### A proxy that asks for a password

Give the user name and password in the address in `HTTPS_PROXY` or
`ALL_PROXY`, percent-encoding any character a URL reserves (`@` is `%40`, `:` is
`%3A`):

```text
HTTPS_PROXY=http://<user>:<password>@proxy.corp.example:3128
```

Credentials come only from the environment, never from `pyeconomics.toml`: the
file holds settings, and is often shared or kept in a repository, which is why it
refuses any key named like a credential ({doc}`keys`). From the variable:

- the user name and password become the `Proxy-Authorization` header of the
  `CONNECT` request alone. The source never receives it;
- they are held as a secret from the moment they are read, and the password, as
  written and decoded, is scrubbed from every log record, warning and error
  message like a key. No manifest, result, export or cache entry carries it;
- a password shorter than 8 characters is refused, because scrubbing a value that
  short would mangle unrelated text;
- every error names the variable, never any part of its value.

A proxy that refuses the credential (HTTP 407) raises a `CredentialError` naming
the variable: the `credential-unavailable` problem ({doc}`../problems`). A proxy
that refuses the tunnel for another reason, or cannot be reached, is a
`TransportError`; a proxy error of 500 or above and an unreachable proxy are
retried like a source's own failures.

### yfinance

The yfinance provider sends through yfinance's own session (curl_cffi), not
pyeconomics' transport. curl_cffi reads the proxy variables itself, under curl's
rules, so the `proxy` setting and the checks above do not reach it.

## In a browser

pyeconomics runs in the browser through Pyodide: the in-browser examples
({doc}`../wasm/index`) and xlwings Lite ({doc}`../how-to/xlwings-lite`). Models
run there exactly as anywhere else. Fetching data does not, because a page may
read another site only when that site allows it (the browser's cross-origin
rules), most data sources do not, and a page cannot set a proxy.

So in a browser:

- the HTTPS transport refuses before it sends anything, with a
  `BrowserFetchError` (a `TransportError`, the `browser-cannot-fetch` problem)
  that says why and points to the local app;
- the cache keeps nothing and makes no file;
- a model reads data only from values you pass in yourself.

To fetch data, run pyeconomics on your own machine. The local app serves this
site there, with live data:

```text
pip install "pyeconomics[app]"
pyeconomics serve
```
