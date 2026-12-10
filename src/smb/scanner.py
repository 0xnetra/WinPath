
import os
from datetime import datetime

from smb.file_classifier import classify_file


def _scan_directory(
    connection,
    share_name,
    directory_parts,
    depth,
    max_depth,
    results
):
    """
    Scan one directory and recursively inspect its subdirectories.
    """

    remote_path = "\\" + "\\".join(directory_parts + ["*"])

    try:
        entries = connection.listPath(share_name, remote_path)

    except Exception as error:
        folder = "\\".join(directory_parts) or "root"
        print(f"[!] Cannot inspect {folder}: {error}")
        return

    for entry in entries:
        try:
            name = entry.get_longname()

            if name in (".", ".."):
                continue

            relative_path = "\\".join(directory_parts + [name])

            if entry.is_directory():
                print(f"{'  ' * depth}[DIR] {relative_path}/")

                results.append({
                    "name": name,
                    "path": relative_path,
                    "extension": None,
                    "type": "directory",
                    "size": None,
                    "category": "Directory",
                    "modified": None
                })

                if depth < max_depth:
                    _scan_directory(
                        connection,
                        share_name,
                        directory_parts + [name],
                        depth + 1,
                        max_depth,
                        results
                    )
                elif depth == max_depth:
                    print(
                        f"{'  ' * (depth + 1)}"
                        f"[!] Maximum scan depth reached: "
                        f"{relative_path}"
                    )

            else:
                size = entry.get_filesize()
                extension = os.path.splitext(name)[1].lower()
                category = classify_file(name)

                modified = None

                try:
                    modified = datetime.fromtimestamp(
                        entry.get_mtime_epoch()
                    ).isoformat(sep=" ", timespec="seconds")
                except (AttributeError, OSError, ValueError):
                    pass

                print(
                    f"{'  ' * depth}[{category.upper()}] "
                    f"{relative_path} ({size} bytes)"
                )

                results.append({
                    "name": name,
                    "path": relative_path,
                    "extension": extension,
                    "type": "file",
                    "size": size,
                    "category": category,
                    "modified": modified
                })

        except Exception as error:
            print(f"[!] Could not process an entry: {error}")


def list_share_contents(connection, share_name, max_depth=5):
    """
    Start a recursive scan of an SMB share.
    """

    if connection is None:
        print("[-] No active SMB connection.")
        return []

    if not isinstance(share_name, str) or not share_name.strip():
        print("[-] Invalid share name.")
        return []

    if (
        isinstance(max_depth, bool)
        or not isinstance(max_depth, int)
        or max_depth < 0
    ):
        print("[-] Maximum scan depth must be a non-negative integer.")
        return []

    share_name = share_name.strip()

    print(f"\n[+] Scanning share: {share_name}")

    results = []

    _scan_directory(
        connection,
        share_name,
        [],
        0,
        max_depth,
        results
    )

    directories = sum(
        1 for item in results
        if item["type"] == "directory"
    )

    files = sum(
        1 for item in results
        if item["type"] == "file"
    )

    print("\n[+] Scan summary:")
    print(f"    Directories: {directories}")
    print(f"    Files:       {files}")

    return results
