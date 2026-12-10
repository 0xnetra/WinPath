
import math
from getpass import getpass

from smb.connection import get_credentials, connect_to_server
from smb.shares import discover_shares
from smb.scanner import list_share_contents
from smb.inventory import save_inventory
from smb.search import (
    load_inventory,
    search_inventory,
    search_by_extension,
    search_by_path,
    search_by_size,
    search_by_modified_date,
    filter_inventory
)
from smb.file_reader import preview_remote_file
from smb.content_search import scan_inventory_contents
from smb.reporting import save_investigation_report
from smb.downloader import download_remote_file


INVESTIGATION_PROFILES = {
    "1": {
        "name": "Credential Investigation",
        "keywords": [
            "password", "passwd", "username",
            "secret", "token", "api_key",
            "apikey", "credential"
        ]
    },
    "2": {
        "name": "Configuration Investigation",
        "keywords": [
            "database", "server", "connection string",
            "config", "hostname", "db_host",
            "db_user", "db_password"
        ]
    },
    "3": {
        "name": "Backup Investigation",
        "keywords": [
            "backup", "archive", "dump",
            "export", "snapshot", "restore"
        ]
    }
}


def show_banner():
    print("""
========================
       WINPATH
 Linux Share Auditor
========================
""")


def show_menu():
    print("\n========== MAIN MENU ==========")
    print("1. Scan a new SMB share")
    print("2. Investigate saved inventory")
    print("3. Preview a remote file")
    print("4. Content investigation")
    print("5. Download a selected file")
    print("6. Exit")

    return input("\nSelect an option: ").strip()


def display_results(matches):
    print(f"\n[+] {len(matches)} matching files found:")

    for item in matches:
        print(
            f"    {item['path']} "
            f"({item['size']} bytes)"
        )


def connect_from_inventory(metadata):
    """
    Connect using the server and share saved in an inventory.
    Credentials are still entered at runtime.
    """

    server = metadata.get("server")
    share_name = metadata.get("share")

    if not server or not share_name:
        print("[-] This inventory does not contain connection details.")
        print("[!] Run Option 1 again to create a new inventory.")
        return None, None, None

    print(f"\n[+] Using saved target: {server}")
    print(f"[+] Using saved share: {share_name}")

    username = input(
        "Enter username (leave blank for anonymous): "
    ).strip()

    if username:
        password = getpass("Enter password: ")
    else:
        password = ""

    connection = connect_to_server(
        server,
        username,
        password
    )

    if not connection:
        return None, None, None

    return connection, server, share_name


def get_size_filters(min_input, max_input):
    """
    Convert size filters from KB to bytes.
    Reject negative and non-finite values.
    """

    min_value = float(min_input) if min_input else None
    max_value = float(max_input) if max_input else None

    if (
        (min_value is not None and not math.isfinite(min_value))
        or (max_value is not None and not math.isfinite(max_value))
    ):
        raise ValueError("File sizes must be finite numbers.")

    if (
        (min_value is not None and min_value < 0)
        or (max_value is not None and max_value < 0)
    ):
        raise ValueError("File sizes cannot be negative.")

    min_size = (
        int(min_value * 1024)
        if min_value is not None else None
    )

    max_size = (
        int(max_value * 1024)
        if max_value is not None else None
    )

    if (
        min_size is not None
        and max_size is not None
        and min_size > max_size
    ):
        raise ValueError("Minimum size cannot exceed maximum size.")

    return min_size, max_size


def combined_search(saved_results):
    print("\n========== COMBINED SEARCH ==========")
    print("Leave any filter blank to skip it.")

    keyword = input("Filename keyword: ").strip() or None
    extension = input("File extension (e.g. txt or .pdf): ").strip() or None
    category = input("Category: ").strip() or None
    path_keyword = input("Folder / path keyword: ").strip() or None

    try:
        min_input = input("Minimum size in KB: ").strip()
        max_input = input("Maximum size in KB: ").strip()

        min_size, max_size = get_size_filters(
            min_input,
            max_input
        )

        start_date = input("Start date YYYY-MM-DD: ").strip() or None
        end_date = input("End date YYYY-MM-DD: ").strip() or None

        matches = filter_inventory(
            saved_results,
            keyword=keyword,
            extension=extension,
            category=category,
            path_keyword=path_keyword,
            min_size=min_size,
            max_size=max_size,
            start_date=start_date,
            end_date=end_date
        )

        display_results(matches)

    except ValueError as error:
        print(f"[-] {error}")


def preview_file():
    print("\n========== REMOTE FILE PREVIEW ==========")

    inventory_path = input(
        "\nEnter inventory file path: "
    ).strip()

    saved_results, metadata = load_inventory(
        inventory_path,
        include_metadata=True
    )

    if not saved_results:
        print("[-] No inventory loaded.")
        return

    connection, server, share_name = connect_from_inventory(metadata)

    if not connection:
        return

    try:
        remote_path = input(
            "\nEnter file path inside the share: "
        ).strip()

        if not remote_path:
            print("[-] File path cannot be empty.")
            return

        preview_remote_file(
            connection,
            share_name,
            remote_path
        )

    finally:
        try:
            connection.logoff()
        except Exception as error:
            print(f"[!] Could not close SMB connection cleanly: {error}")


def choose_investigation_profile():
    print("\n========== INVESTIGATION PROFILES ==========")
    print("1. Credential Investigation")
    print("2. Configuration Investigation")
    print("3. Backup Investigation")
    print("4. Custom Investigation")

    choice = input("\nSelect an investigation profile: ").strip()

    if choice in INVESTIGATION_PROFILES:
        profile = INVESTIGATION_PROFILES[choice]

        print(f"\n[+] Selected: {profile['name']}")
        print("[+] Search keywords:")

        for keyword in profile["keywords"]:
            print(f"    {keyword}")

        return profile["name"], profile["keywords"]

    elif choice == "4":
        keyword_input = input(
            "\nEnter your own keywords separated by commas: "
        ).strip()

        keywords = [
            word.strip()
            for word in keyword_input.split(",")
            if word.strip()
        ]

        if not keywords:
            print("[-] You must enter at least one keyword.")
            return None, None

        return "Custom Investigation", keywords

    else:
        print("[-] Invalid investigation profile.")
        return None, None


def group_findings_by_priority(findings):
    """
    Organise findings into HIGH, MEDIUM and LOW groups.
    """

    grouped = {
        "HIGH": [],
        "MEDIUM": [],
        "LOW": []
    }

    for finding in findings:
        priority = finding.get("priority", "LOW")

        if priority not in grouped:
            priority = "LOW"

        grouped[priority].append(finding)

    return grouped


def content_investigation():
    print("\n========== CONTENT INVESTIGATION ==========")

    profile_name, keywords = choose_investigation_profile()

    if not keywords:
        return

    inventory_path = input(
        "\nEnter inventory file path: "
    ).strip()

    saved_results, metadata = load_inventory(
        inventory_path,
        include_metadata=True
    )

    if not saved_results:
        print("[-] No inventory loaded.")
        return

    print(f"[+] Loaded {len(saved_results)} inventory records.")

    connection, server, share_name = connect_from_inventory(metadata)

    if not connection:
        return

    try:
        investigation_results = scan_inventory_contents(
            connection,
            share_name,
            saved_results,
            keywords
        )

        findings = investigation_results["findings"]
        summary = investigation_results["summary"]

        grouped_findings = group_findings_by_priority(findings)

        save_investigation_report(
            server,
            share_name,
            profile_name,
            keywords,
            grouped_findings,
            summary
        )

    finally:
        try:
            connection.logoff()
        except Exception as error:
            print(f"[!] Could not close SMB connection cleanly: {error}")


def download_selected_file():
    print("\n========== SELECTIVE FILE DOWNLOAD ==========")

    inventory_path = input(
        "\nEnter inventory file path: "
    ).strip()

    saved_results, metadata = load_inventory(
        inventory_path,
        include_metadata=True
    )

    if not saved_results:
        print("[-] No inventory loaded.")
        return

    # Only display valid file entries with safe relative paths.
    files = []

    for item in saved_results:
        if not isinstance(item, dict):
            continue

        if item.get("type") != "file":
            continue

        remote_path = item.get("path")

        if not isinstance(remote_path, str) or not remote_path.strip():
            continue

        normalised_path = remote_path.replace("/", "\\").lstrip("\\")
        path_parts = normalised_path.split("\\")

        if (
            not normalised_path
            or any(part in ("", ".", "..") for part in path_parts)
        ):
            continue

        files.append(item)

    if not files:
        print("[-] No valid files found in this inventory.")
        return

    print("\n[+] Available files:")

    for number, item in enumerate(files, start=1):
        size = item.get("size", "Unknown")

        print(
            f"{number}. {item['path']} "
            f"({size} bytes)"
        )

    selection = input(
        "\nEnter the number of the file to download: "
    ).strip()

    try:
        selection = int(selection)

        if selection < 1 or selection > len(files):
            print("[-] Invalid file selection.")
            return

    except ValueError:
        print("[-] Please enter a valid number.")
        return

    selected_file = files[selection - 1]
    remote_path = selected_file["path"]

    print(f"\n[+] Selected: {remote_path}")

    confirm = input(
        "Download this file? (y/n): "
    ).strip().lower()

    if confirm != "y":
        print("[!] Download cancelled.")
        return

    connection, server, share_name = connect_from_inventory(metadata)

    if not connection:
        return

    try:
        destination_dir = input(
            "\nEnter local download folder "
            "(press Enter for 'downloads'): "
        ).strip()

        if not destination_dir:
            destination_dir = "downloads"

        download_remote_file(
            connection,
            server,
            share_name,
            remote_path,
            destination_dir
        )

    finally:
        try:
            connection.logoff()
        except Exception as error:
            print(
                f"[!] Could not close SMB connection cleanly: {error}"
            )


def main():
    show_banner()

    while True:
        try:
            choice = show_menu()

            if choice == "1":
                server, username, password = get_credentials()

                if not server:
                    continue

                connection = connect_to_server(
                    server,
                    username,
                    password
                )

                if connection:
                    try:
                        discover_shares(connection)

                        share_name = input(
                            "\nEnter share name to scan: "
                        ).strip()

                        if not share_name:
                            print("[-] Share name cannot be empty.")
                            continue

                        results = list_share_contents(
                            connection,
                            share_name
                        )

                        save_inventory(
                            results,
                            server,
                            share_name
                        )

                    finally:
                        try:
                            connection.logoff()
                        except Exception as error:
                            print(
                                f"[!] Could not close SMB connection cleanly: {error}"
                            )

            elif choice == "2":
                inventory_path = input(
                    "\nEnter inventory file path: "
                ).strip()

                saved_results = load_inventory(inventory_path)

                if not saved_results:
                    print("[-] No inventory loaded.")
                    continue

                print(
                    f"\n[+] Loaded {len(saved_results)} inventory records."
                )

                while True:
                    search_type = input(
                        "\nSearch by:"
                        "\n(1) Filename"
                        "\n(2) Extension"
                        "\n(3) Category"
                        "\n(4) Folder / Path"
                        "\n(5) File size"
                        "\n(6) Modified date"
                        "\n(7) Combined search"
                        "\nOr type 'back' to return: "
                    ).strip()

                    if search_type.lower() == "back":
                        break

                    if search_type == "1":
                        keyword = input("Enter filename keyword: ").strip()
                        matches = search_inventory(
                            saved_results,
                            keyword=keyword
                        )

                    elif search_type == "2":
                        extension = input("Enter file extension: ").strip()
                        matches = search_by_extension(
                            saved_results,
                            extension
                        )

                    elif search_type == "3":
                        category = input("Enter category: ").strip()
                        matches = search_inventory(
                            saved_results,
                            category=category
                        )

                    elif search_type == "4":
                        path_keyword = input("Enter folder or path keyword: ").strip()
                        matches = search_by_path(
                            saved_results,
                            path_keyword
                        )

                    elif search_type == "5":
                        try:
                            min_input = input("Minimum size in KB: ").strip()
                            max_input = input("Maximum size in KB: ").strip()

                            min_size, max_size = get_size_filters(
                                min_input,
                                max_input
                            )

                            matches = search_by_size(
                                saved_results,
                                min_size=min_size,
                                max_size=max_size
                            )

                        except ValueError as error:
                            print(f"[-] {error}")
                            continue

                    elif search_type == "6":
                        start_date = input("Start date YYYY-MM-DD: ").strip()
                        end_date = input("End date YYYY-MM-DD: ").strip()

                        matches = search_by_modified_date(
                            saved_results,
                            start_date=start_date or None,
                            end_date=end_date or None
                        )

                    elif search_type == "7":
                        combined_search(saved_results)
                        continue

                    else:
                        print("[-] Invalid search option.")
                        continue

                    display_results(matches)

            elif choice == "3":
                preview_file()

            elif choice == "4":
                content_investigation()

            elif choice == "5":
                download_selected_file()

            elif choice == "6":
                print("\n[+] Exiting WinPath.")
                break

            else:
                print("[-] Invalid option. Please select 1, 2, 3, 4, 5 or 6.")

        except (KeyboardInterrupt, EOFError):
            print("\n[!] Input interrupted. Returning to the main menu.")

        except Exception as error:
            print(f"\n[-] Unexpected error: {error}")
            print("[!] WinPath will return to the main menu.")


if __name__ == "__main__":
    main()
