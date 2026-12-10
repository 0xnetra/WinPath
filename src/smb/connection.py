
import ipaddress
from getpass import getpass
from impacket.smbconnection import SMBConnection


def get_credentials():
    server = input("Enter target IP address: ").strip()

    if not server:
        print("[-] Target IP address cannot be empty.")
        return None, None, None

    try:
        ipaddress.ip_address(server)
    except ValueError:
        print("[-] Please enter a valid IPv4 or IPv6 address.")
        return None, None, None

    username = input(
        "Enter username (leave blank for anonymous): "
    ).strip()

    if username:
        password = getpass("Enter password: ")
    else:
        password = ""

    return server, username, password


def connect_to_server(server, username, password):
    """
    Connect to an SMB server using authenticated
    or anonymous access.
    """

    if not isinstance(server, str) or not server.strip():
        print("[-] Invalid target address.")
        return None

    try:
        ipaddress.ip_address(server.strip())
    except ValueError:
        print("[-] Invalid IP address.")
        return None

    connection = None

    try:
        connection = SMBConnection(
            server.strip(),
            server.strip(),
            sess_port=445,
            timeout=10
        )

        connection.login(username, password)

        print(f"[+] Successfully connected to {server}")

        return connection

    except Exception as error:
        print(f"[-] Connection failed: {error}")

        if connection:
            try:
                connection.close()
            except Exception:
                pass

        return None
