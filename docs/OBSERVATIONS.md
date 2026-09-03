# Observations — DNS Lookup

Every entry below is a real observation from running the actual `resolver.py`.

---

## 1. Different DNS servers return different IPs

Google's DNS (8.8.8.8) returned `142.250.67.46` for google.com. Cloudflare (1.1.1.1) returned `172.217.24.142`. Quad9 (9.9.9.9) returned `172.217.160.110`. Same domain, three different IPs.

This is **DNS-based load balancing**. Google (and most large services) run servers all over the world. Different DNS servers are geographically closer to different answer servers, so they return the IP that's nearest to you. The TTL values also differ (62 vs 161 vs 230 seconds) — each DNS server cached the answer at a different time.

## 2. Reverse lookup: 8.8.8.8 -> dns.google

`gethostbyaddr("8.8.8.8")` returned `dns.google`. This is a **PTR record** in the `in-addr.arpa` zone. Not every IP has a reverse record — `192.0.2.1` (TEST-NET range) returned None. Reverse DNS is used for spam filtering, logging, and verifying that an IP belongs to the domain it claims.

## 3. Resolution time varies

The same domain resolved in 23.8 ms one time and 73.1 ms another. DNS resolution time depends on: how far away the DNS server is, whether the answer is cached, network congestion, and which server answers. There's no fixed "speed of DNS" — it's a live measurement every time.

## 4. Non-existent domains fail fast

`thisdoesnotexist12345xyz.com` raised `socket.gaierror: [Errno 11001] getaddrinfo failed` immediately. The error code 11001 is Windows-specific (WSAHOST_NOT_FOUND). On Linux/macOS you'd get a different error code but the same meaning: no DNS record exists. The failure happens at the OS level, not in Python — the OS asked its configured DNS server and got NXDOMAIN back.

## 5. Raw UDP: no connect, no handshake

The raw DNS queries use UDP (`SOCK_DGRAM`). Unlike TCP, there's no `connect()` — you just `sendto()` the query to port 53 and `recvfrom()` the response. If the response never comes, you get a timeout. There's no handshake, no guaranteed delivery, no ordering. This is exactly how DNS actually works on the internet — UDP for speed, TCP only for large responses or zone transfers.

## 6. DNS wire format is compact

A DNS query for `google.com` is only 33 bytes: 12-byte header + question section (domain encoded as length-prefixed labels, terminated by null byte, plus type and class). The response carries the same header plus answer RRs. The entire exchange fits in a single UDP datagram under normal conditions. This is why DNS is fast — there's almost no overhead.

## 7. TTL = how long you can cache this

Each DNS answer includes a TTL (time to live) in seconds. Google's DNS returned TTL 62 (it had been cached for a while). Cloudflare returned 161 (fresher). Quad9 returned 230 (freshest). Caching DNS servers respect TTL and re-query after it expires. This is why DNS changes don't propagate instantly — caches have to expire first.
