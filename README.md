# DNS Lookup — resolve domains, reverse IPs, compare DNS servers

A command-line tool that shows what actually happens when your computer turns a domain name into an IP address. Uses both the OS resolver (`getaddrinfo`) and raw UDP DNS queries to compare Google, Cloudflare, and Quad9 side by side.

## Why I Built It

Every networked thing — websites, SSH, chat servers, IoT devices — starts with DNS. Before you can connect to anything, you need its IP. I wanted to see that process happen in real time, measure it, and understand what's actually flying over the wire.

## How It Works

1. Enter a domain (`python resolver.py google.com`) — the tool resolves it via the OS, shows all IPs, timing, and a reverse lookup on the first result.
2. Enter an IP (`python resolver.py 8.8.8.8`) — reverse lookup to hostname.
3. After every forward resolution, the tool sends raw UDP DNS queries to three public servers (8.8.8.8, 1.1.1.1, 9.9.9.9) and compares the responses, TTLs, and timing.

## Features

- Forward resolution: domain -> IPv4/IPv6 addresses
- Reverse resolution: IP -> hostname (PTR record)
- Resolution timing (milliseconds)
- Raw UDP DNS queries to compare DNS servers
- DNS response parsing (A records, TTL)
- Clean error handling for non-existent domains

## Tech Stack

- Python 3.11 (`socket`, `struct`, `time`)
- UDP for raw DNS queries
- `unittest` for tests

## Installation

No packages needed. Requires Python 3.8+.

## Usage

```powershell
# resolve a domain
python resolver.py google.com

# reverse lookup an IP
python resolver.py 8.8.8.8

# interactive mode
python resolver.py
# Enter a domain or IP address: example.com
```

## Example

```
Resolving: google.com
  IPv4: 142.251.221.174
  (23.8 ms)
  Reverse: 142.251.221.174 -> pnmaaa-au-in-f14.1e100.net

Comparing DNS servers (raw UDP):
  Google (8.8.8.8): 142.250.67.46  (TTL 62, 42.6 ms)
  Cloudflare (1.1.1.1): 172.217.24.142  (TTL 161, 55.5 ms)
  Quad9 (9.9.9.9): 172.217.160.110  (TTL 230, 66.6 ms)
```

```
Reverse lookup: 8.8.8.8
  8.8.8.8 -> dns.google
  (65.7 ms)
```

```
Resolving: thisdoesnotexist12345.com
  Error: [Errno 11001] getaddrinfo failed
```

## Project Structure

```
dns-lookup/
├── resolver.py            # main tool: resolve, reverse lookup, raw UDP queries
├── tests/
│   └── test_resolver.py   # 6 tests (resolution, reverse, raw DNS, parsing)
├── docs/
│   └── OBSERVATIONS.md    # what was observed running the real system
├── .gitignore
├── LICENSE
└── README.md
```

## Testing

```powershell
python -m unittest discover -s tests -v
```

Latest run: **6 tests, 6 passed.** Tests cover forward resolution, error handling, reverse lookup, raw UDP queries, and DNS response parsing. Tests hit the real network (DNS is inherently remote).

## Results / Observations

| What we tried | What happened |
|---|---|
| Resolve google.com | Multiple IPs, different from each DNS server (load balancing) |
| Reverse lookup 8.8.8.8 | `dns.google` — PTR record exists |
| Reverse lookup 192.0.2.1 | None — no reverse record in TEST-NET range |
| Non-existent domain | `gaierror: [Errno 11001]` — fast failure, NXDOMAIN |
| Same domain, 3 DNS servers | Different IPs, different TTLs, different timings |
| UDP query vs TCP connect | UDP: sendto + recvfrom, no handshake. Much lighter. |

Full detail: [docs/OBSERVATIONS.md](docs/OBSERVATIONS.md).

## Limitations

- **A records only** — the raw UDP parser handles A records. AAAA, MX, CNAME, TXT require parsing more record types.
- **No caching** — every run re-queries. A real resolver caches answers until TTL expires.
- **No EDNS or TCP fallback** — large responses (DNSSEC, DNS over TCP) aren't handled.
- **Resolution depends on the OS** — the `getaddrinfo` path uses whatever DNS servers your OS is configured with. The raw UDP path is explicit.
- **Timing is approximate** — includes Python overhead, not just network RTT.

## Future Work

- Parse AAAA, MX, CNAME, TXT record types
- Add DNS caching with TTL tracking
- Support DNS-over-HTTPS (DoH) for comparison
- Add a `--repeat N` flag to measure resolution time variance
- Compare UDP vs TCP DNS query behavior

## License

MIT — see [LICENSE](LICENSE).
