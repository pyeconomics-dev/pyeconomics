# Proxy and browser rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 6 Step 6, which adds proxies and the Pyodide boundary (issues #113,
#114 and #116; `docs/data/networks.md`):

- `data/transport/proxy.py` is the one reader of `HTTPS_PROXY`, `ALL_PROXY`,
  `HTTP_PROXY` and `NO_PROXY` (`PROXY_VARIABLES`), through the standard
  library's `getproxies_environment` and `proxy_bypass_environment`, and of the
  `proxy` setting, used only where no variable names a proxy. The transport reads
  them at each request and parses again only when a salted hash of them changes:
  never keep their raw values.
- A proxy's user information is a credential: read only from a variable, held as
  a `Secret("proxy", <Basic token>)` at once, its password registered with
  redaction as written and decoded, and refused under 8 characters. Only
  `ProxyRoute.headers()`, in `data/transport/`, reveals it, and only on the
  `CONNECT` request (urllib3's `proxy_headers`). The `proxy` setting refuses user
  information, and no message about a proxy quotes any part of its URL.
- HTTPS goes through a proxy only by `CONNECT` (`ProxyManager`,
  `use_forwarding_for_https=False`); `check_host` runs on the target before the
  tunnel, every redirect hop chooses its proxy afresh, and no proxy host joins an
  allowlist. A 407 is `CredentialError` (`credential-unavailable`) naming the
  variable. The image and the deploys set no proxy variable
  (`tests/server/test_container.py`).
- Proxy tests run on loopback (`LOOPBACK_ONLY`) with `tests/providers/
  proxy_support.py`: a per-test certificate authority, a TLS source and a
  `CONNECT` proxy that records request lines only. Start each in a `with` block,
  so its threads are joined. `test_provider_proxy.py` puts every HTTPS provider's
  first success case through it; a new provider passes there or says why not.
  Plant a proxy password with `secrets`, never a literal, and write a URL with
  user information in a document only with placeholders in angle brackets: the
  gate's `credential-url` rule refuses any other.
- In a browser (`sys.platform == "emscripten"`, read once into `_BROWSER` in
  `transport/http.py` and `cache/store.py`), `HttpTransport.send` raises
  `BrowserFetchError` (`browser-cannot-fetch`, 501, exit 7) before anything else,
  and the store raises `BrowserStoreError` before `sqlite3` is imported or a file
  is made, which the cache turns off quietly. `Platform` and `ProviderInfo` keep
  their shapes. ci.yml's `pyodide` job proves both with
  `scripts/browser_boundary.py`, which exits 2 off Emscripten;
  `tests/data/test_browser_boundary.py` runs its checks on CPython with both
  constants patched. `errors.LOCAL_APP` is the command the site's `LOCAL_APP`
  gives (`tests/web/test_explorer_constants.py`).
