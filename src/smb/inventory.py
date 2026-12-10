
import json
import os
from datetime import datetime, timezone


def save_inventory(results, server, share_name):
    """
    Save SMB scan results and connection details
    to a local JSON inventory.
    """

    if not isinstance(results, list):
        print("[-] Invalid inventory data.")
        return None

    if not server or not isinstance(server, str):
        print("[-] Invalid server address.")
        return None

    if (
        not share_name
        or share_name in (".", "..")
        or any(char in share_name for char in ("/", "\\"))
    ):
        print("[-] Invalid share name.")
        return None

    inventory = {
        "server": server,
        "share": share_name,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "files": results
    }

    try:
        os.makedirs("reports", exist_ok=True)

        filename = f"{share_name}_inventory.json"
        filepath = os.path.join("reports", filename)

        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(inventory, file, indent=4)

        print(f"\n[+] Inventory saved to: {filepath}")

        return filepath

    except (OSError, TypeError, ValueError) as error:
        print(f"[-] Could not save inventory: {error}")
        return None
