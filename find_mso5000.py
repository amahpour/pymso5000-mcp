#!/usr/bin/env python3
"""
Simple MSO5000 Network Discovery

This script will automatically find your Rigol MSO5000 oscilloscope on the network.
The MSO5000 uses raw TCP sockets on port 5555 (not VISA).
"""

import socket
from concurrent.futures import ThreadPoolExecutor, as_completed


def get_local_network():
    """Get the local network range"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return ".".join(local_ip.split(".")[:-1])
    except Exception:
        return "192.168.1"


def test_mso5000_connection(ip, port=5555, connect_timeout=3.0, read_timeout=3.0):
    """Return the *IDN? reply if ip:port is a Rigol MSO5000, else False."""
    try:
        with socket.create_connection((ip, port), timeout=connect_timeout) as sock:
            sock.settimeout(read_timeout)
            sock.sendall(b"*IDN?\n")
            response = sock.recv(4096).decode("utf-8", errors="ignore").strip()
        if "RIGOL" in response.upper() and "MSO5" in response.upper():
            return response
        return False
    except Exception:
        return False


def find_mso5000(verbose=False, port=5555):
    """Find an MSO5000 by asking every host on the local /24 for *IDN? on port 5555.

    Hosts are tried in parallel with short timeouts, so a scan takes a few
    seconds. Nothing is printed unless verbose: the MCP server imports this,
    and its stdout is the MCP protocol stream.
    """
    say = print if verbose else (lambda *args, **kwargs: None)
    network_base = get_local_network()
    say(f"Scanning {network_base}.1-254 on port {port}...")

    ips = [f"{network_base}.{i}" for i in range(1, 255)]
    with ThreadPoolExecutor(max_workers=64) as executor:
        futures = {
            executor.submit(test_mso5000_connection, ip, port, 0.5, 2.0): ip for ip in ips
        }
        for future in as_completed(futures):
            device_id = future.result()
            if device_id:
                executor.shutdown(wait=False, cancel_futures=True)
                ip = futures[future]
                say(f"Found MSO5000 at {ip}: {device_id}")
                return ip, device_id

    say("No MSO5000 found on the network.")
    return None


def test_ip(ip, port=5555):
    """Test a single IP for MSO5000 connectivity. Returns device ID string or None."""
    result = test_mso5000_connection(ip, port)
    if result:
        return result
    return None


def main():
    """Main function"""
    print("Rigol MSO5000 Network Discovery")
    print("=" * 40)

    result = find_mso5000(verbose=True)

    if result:
        ip, device_id = result
        print(f"\nSUCCESS! Your MSO5000 is at: {ip}")
        print(f"\nTo use it in your code:")
        print(f"  from pymso5000.mso5000 import MSO5000")
        print(f"  mso = MSO5000(address='{ip}')")
        print(f"  mso.connect()")
    else:
        print(f"\nMSO5000 not found.")
        print(f"\nTroubleshooting:")
        print(f"1. Make sure your MSO5000 is connected to the network")
        print(f"2. Check that LAN is enabled on the oscilloscope")
        print(f"3. Verify the device has a valid IP address")


if __name__ == "__main__":
    main()
