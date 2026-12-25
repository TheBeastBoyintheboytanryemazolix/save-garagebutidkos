#!/usr/bin/env python3
import argparse
import ipaddress
import json
import select
import socket
import sys
import time


SRCH = b"SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00030000\n"


def parse_response(response, address):
    fields = {}
    for line in response.splitlines():
        if b":" in line:
            key, value = line.split(b":", 1)
            fields[key.decode()] = value.decode()
    return {
        "host": address[0],
        "name": fields.get("host-name", "PS5"),
        "type": fields.get("host-type", "PS5"),
        "hostId": fields.get("host-id", ""),
        "firmware": fields.get("system-version", "unknown"),
        "requestPort": fields.get("host-request-port", ""),
        "network": fields.get("host-network", ""),
        "address": fields.get("host-address", ""),
    }


def wifi():
    """(address, netmask) of an iPhone or iPad's Wi-Fi (en0), or None."""
    import netifs
    for a in netifs.addresses().get("en0", []):
        if a.family == socket.AF_INET and a.netmask and ipaddress.ip_address(a.address).is_private:
            return a.address, a.netmask
    return None


def discover_wifi(manual, timeout, port=1006):
    """The method of GarlicTransfer iOS (LANDiscovery.swift, GPL-3.0): unicast only, on Wi-Fi only, bound to the
    Wi-Fi address, paced, reading answers while still sending. Ported from Swift."""
    found = wifi()
    if not found:
        return []
    local, mask = found
    if manual:
        targets = [manual]
    else:
        net = ipaddress.ip_network("%s/%s" % (local, mask), strict=False)
        if net.prefixlen < 24:
            net = ipaddress.ip_network(local + "/24", strict=False)
        targets = [str(h) for h in net.hosts() if str(h) != local]
    consoles = {}
    expected = set(targets)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((local, 0))
        sock.setblocking(False)

        def send(target):
            try:
                sock.sendto(SRCH, (target, port))
                return True
            except OSError:
                return False

        def read(wait):
            if not select.select([sock], [], [], wait)[0]:
                return
            for _ in range(32):
                try:
                    response, address = sock.recvfrom(4096)
                except OSError:
                    return
                if address[0] in expected and response.startswith(b"HTTP/1.1"):
                    consoles[address[0]] = parse_response(response, address)

        sent = 0
        for target in targets:
            sent += send(target)
            if len(targets) > 1:
                read(0.004)
        deadline = time.monotonic() + max(0.2, min(timeout, 6))
        retry = time.monotonic() + 0.6
        while time.monotonic() < deadline:
            if manual and time.monotonic() >= retry:
                sent += send(manual)
                retry = time.monotonic() + 0.6
            read(0.1)
            if manual and consoles:
                break
    if not sent:
        raise OSError("Wi-Fi requests could not be sent. Allow Local Network access in Settings.")
    return list(consoles.values())


def discover_routes(routes, timeout, port=1006):
    if sys.platform == "ios":
        hosts = [t for _, t in routes if not t.endswith(".255")]
        return discover_wifi(hosts[0] if hosts else None, timeout, port)
    consoles = {}
    sockets = []
    try:
        for bind, target in routes:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                # Windows surfaces an ICMP "port unreachable" from an earlier broadcast as a ConnectionResetError
                # (WinError 10054) on a later recvfrom, which would crash discovery. Turn that off so a stray ICMP
                # reply (a device on the LAN that isn't a PS5) can't kill the search.
                if hasattr(socket, "SIO_UDP_CONNRESET"):
                    try:
                        sock.ioctl(socket.SIO_UDP_CONNRESET, False)
                    except OSError:
                        pass
                if bind:
                    sock.bind((bind, 0))
                sock.setblocking(False)
                sock.sendto(SRCH, (target, port))
            except OSError:
                sock.close()
                continue
            sockets.append(sock)

        deadline = time.monotonic() + timeout
        while sockets and time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            readable, _, _ = select.select(sockets, [], [], min(0.2, remaining))
            for sock in readable:
                while True:
                    try:
                        response, address = sock.recvfrom(4096)
                    except BlockingIOError:
                        break
                    except OSError:
                        # a stray ICMP reply (e.g. WinError 10054 on Windows) or other non-fatal recv error: stop
                        # reading this socket for now and let the other routes and the timeout carry on
                        break
                    if response.startswith(b"HTTP/1.1"):
                        console = parse_response(response, address)
                        consoles[address[0]] = console
    finally:
        for sock in sockets:
            sock.close()
    return list(consoles.values())


def discover(broadcast, timeout):
    return discover_routes([("", broadcast)], timeout)


def main():
    parser = argparse.ArgumentParser(description="Discover PS5 consoles using SRCH")
    parser.add_argument("--broadcast", default="255.255.255.255")
    parser.add_argument("--routes", help="JSON list of {bind, target} discovery routes")
    parser.add_argument("--port", type=int, default=1006)
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args()
    if args.routes:
        routes = [(item.get("bind", ""), item["target"]) for item in json.loads(args.routes)]
    else:
        routes = [("", args.broadcast)]
    print(json.dumps({"consoles": discover_routes(routes, args.timeout, args.port)}), flush=True)


if __name__ == "__main__":
    main()
