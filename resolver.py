import socket
import struct
import time
import sys


def resolve(domain):
    """Resolve a domain name to a list of (family_name, ip) tuples."""
    results = socket.getaddrinfo(domain, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    ips = []
    seen = set()
    for family, _, _, _, sockaddr in results:
        ip = sockaddr[0]
        fam = "IPv4" if family == socket.AF_INET else "IPv6"
        if (fam, ip) not in seen:
            seen.add((fam, ip))
            ips.append((fam, ip))
    return ips


def reverse_lookup(ip):
    """Reverse-lookup an IP address to a hostname. Returns None on failure."""
    try:
        hostname, _, _ = socket.gethostbyaddr(ip)
        return hostname
    except (socket.herror, socket.gaierror):
        return None


def dns_query_raw(domain, dns_server, timeout=3):
    """
    Send a raw DNS A-record query over UDP and return
    (response_bytes, elapsed_ms) or raise on failure.
    This teaches UDP: no connect, sendto/recvfrom, fire-and-forget.
    """
    # --- build the DNS query ---
    # Header: ID=0xAAAA, flags=standard query, 1 question
    header = struct.pack("!HHHHHH", 0xAAAA, 0x0100, 1, 0, 0, 0)

    # Question section: encode domain name as length-prefixed labels
    question = b""
    for label in domain.split("."):
        question += struct.pack("!B", len(label)) + label.encode()
    question += b"\x00"                          # end of name
    question += struct.pack("!HH", 1, 1)         # type A, class IN

    packet = header + question

    # --- send over UDP ---
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        start = time.time()
        sock.sendto(packet, (dns_server, 53))
        response, _ = sock.recvfrom(512)
        elapsed = (time.time() - start) * 1000
        return response, elapsed
    finally:
        sock.close()


def parse_dns_response(response):
    """
    Parse the answer section of a DNS response. Returns a list of
    (domain, ttl, ip) tuples. Only handles A records for now.
    """
    # skip header (12 bytes) and question section
    offset = 12
    # skip question: name + type(2) + class(2)
    while response[offset] != 0:
        length = response[offset]
        if length >= 192:                       # pointer — question ends
            offset += 2
            break
        offset += 1 + length
    else:
        offset += 1                             # skip the 0x00 terminator
    offset += 4                                 # skip type + class

    answers = []
    # parse answer RRs
    answer_count = struct.unpack("!H", response[6:8])[0]
    for _ in range(answer_count):
        # name (possibly compressed)
        if response[offset] >= 192:
            offset += 2
        else:
            while response[offset] != 0:
                offset += 1 + response[offset]
            offset += 1
        rtype, rclass, ttl, rdlength = struct.unpack("!HHIH", response[offset:offset+10])
        offset += 10
        if rtype == 1 and rdlength == 4:        # A record
            ip = ".".join(str(b) for b in response[offset:offset+4])
            answers.append((ip, ttl))
        offset += rdlength
    return answers


def query_dns_server(domain, dns_server, dns_name):
    """Query a specific DNS server and print the result."""
    try:
        response, elapsed = dns_query_raw(domain, dns_server)
        answers = parse_dns_response(response)
        if answers:
            for ip, ttl in answers:
                print(f"  {dns_name} ({dns_server}): {ip}  (TTL {ttl}, {elapsed:.1f} ms)")
        else:
            print(f"  {dns_name} ({dns_server}): no A record  ({elapsed:.1f} ms)")
    except socket.timeout:
        print(f"  {dns_name} ({dns_server}): timed out")
    except Exception as e:
        print(f"  {dns_name} ({dns_server}): {e}")


def main():
    if len(sys.argv) > 1:
        target = sys.argv[1]
    else:
        target = input("Enter a domain or IP address: ").strip()

    if not target:
        print("Nothing entered.")
        return

    # --- detect: is this an IP or a domain? ---
    try:
        socket.inet_pton(socket.AF_INET, target)
        ip_version = 4
    except socket.error:
        try:
            socket.inet_pton(socket.AF_INET6, target)
            ip_version = 6
        except socket.error:
            ip_version = None

    if ip_version:
        # === reverse lookup ===
        print(f"Reverse lookup: {target}")
        start = time.time()
        hostname = reverse_lookup(target)
        elapsed = (time.time() - start) * 1000
        if hostname:
            print(f"  {target} -> {hostname}")
        else:
            print(f"  {target} -> (no reverse record found)")
        print(f"  ({elapsed:.1f} ms)")
    else:
        # === forward resolution ===
        print(f"Resolving: {target}")
        start = time.time()
        try:
            ips = resolve(target)
        except socket.gaierror as e:
            print(f"  Error: {e}")
            return
        elapsed = (time.time() - start) * 1000

        if ips:
            for fam, ip in ips:
                print(f"  {fam}: {ip}")
        else:
            print("  (no addresses found)")
        print(f"  ({elapsed:.1f} ms)")

        # reverse lookup the first result
        if ips:
            first_ip = ips[0][1]
            rev = reverse_lookup(first_ip)
            if rev:
                print(f"  Reverse: {first_ip} -> {rev}")

        # --- compare DNS servers via raw UDP ---
        print("\nComparing DNS servers (raw UDP):")
        servers = [
            ("Google",    "8.8.8.8"),
            ("Cloudflare","1.1.1.1"),
            ("Quad9",     "9.9.9.9"),
        ]
        for name, addr in servers:
            query_dns_server(target, addr, name)


if __name__ == "__main__":
    main()
