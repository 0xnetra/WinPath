
import os


TEXT_EXTENSIONS = {
    ".txt", ".ini", ".conf", ".cfg", ".env",
    ".yaml", ".yml", ".json", ".xml", ".csv",
    ".log", ".sql", ".py", ".ps1", ".bat",
    ".sh", ".md", ".html", ".htm", ".properties"
}


KEYWORD_PRIORITIES = {
    "password": "HIGH",
    "passwd": "HIGH",
    "secret": "HIGH",
    "token": "HIGH",
    "api_key": "HIGH",
    "apikey": "HIGH",
    "credential": "HIGH",
    "connection string": "HIGH",
    "db_password": "HIGH",

    "username": "MEDIUM",
    "db_user": "MEDIUM",
    "backup": "MEDIUM",
    "archive": "MEDIUM",
    "dump": "MEDIUM",

    "database": "LOW",
    "server": "LOW",
    "config": "LOW",
    "hostname": "LOW",
    "export": "LOW",
    "snapshot": "LOW",
    "restore": "LOW"
}


PRIORITY_RANKS = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3
}


def get_keyword_priority(keyword):
    """
    Return the priority assigned to a matched keyword.
    Unknown custom keywords default to LOW.
    """

    if not isinstance(keyword, str):
        return "LOW"

    return KEYWORD_PRIORITIES.get(keyword.lower(), "LOW")


def get_overall_priority(matches):
    """
    Determine the highest priority among matched keywords.
    """

    if not matches:
        return "LOW"

    return max(
        (get_keyword_priority(keyword) for keyword in matches),
        key=lambda priority: PRIORITY_RANKS[priority]
    )


class FileTooLarge(Exception):
    """Raised when a remote file exceeds the content search limit."""
    pass


class IncompleteFileRead(Exception):
    """Raised when fewer bytes arrive than the server reported."""
    pass


def search_remote_file(
    connection,
    share_name,
    remote_path,
    keywords,
    max_size=262144
):
    """
    Search one remote text file for specified keywords.
    Default maximum file size: 256 KB.
    """

    if connection is None:
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": "No active SMB connection."
        }

    if not isinstance(share_name, str) or not share_name.strip():
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": "Invalid share name."
        }

    if not isinstance(remote_path, str):
        return {
            "path": "",
            "status": "error",
            "matches": [],
            "error": "Invalid remote file path."
        }

    if (
        isinstance(max_size, bool)
        or not isinstance(max_size, int)
        or max_size <= 0
    ):
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": "Maximum file size must be a positive integer."
        }

    if not isinstance(keywords, (list, tuple)):
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": "Keywords must be supplied as a list."
        }

    clean_keywords = []
    seen_keywords = set()

    for keyword in keywords:
        if not isinstance(keyword, str):
            continue

        keyword = keyword.strip()

        if keyword and keyword.lower() not in seen_keywords:
            clean_keywords.append(keyword)
            seen_keywords.add(keyword.lower())

    if not clean_keywords:
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": "No valid keywords supplied."
        }

    # Normalise and validate the remote path.
    remote_path = remote_path.replace("/", "\\").lstrip("\\")
    path_parts = remote_path.split("\\")

    if (
        not remote_path
        or any(part in ("", ".", "..") for part in path_parts)
    ):
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": "Invalid remote file path."
        }

    extension = os.path.splitext(remote_path)[1].lower()

    if extension not in TEXT_EXTENSIONS:
        return {
            "path": remote_path,
            "status": "skipped",
            "matches": []
        }

    filename = path_parts[-1]
    directory_parts = path_parts[:-1]

    if directory_parts:
        directory = "\\" + "\\".join(directory_parts + ["*"])
    else:
        directory = "\\*"

    try:
        entries = connection.listPath(
            share_name.strip(),
            directory
        )

        file_size = None

        for entry in entries:
            if (
                entry.get_longname() == filename
                and not entry.is_directory()
            ):
                file_size = entry.get_filesize()
                break

        if file_size is None:
            return {
                "path": remote_path,
                "status": "not_found",
                "matches": []
            }

        if file_size < 0:
            raise ValueError("Invalid remote file size.")

        if file_size > max_size:
            return {
                "path": remote_path,
                "status": "too_large",
                "matches": []
            }

        # Collect the remote file contents.
        file_contents = bytearray()

        def collect_data(data):
            if len(file_contents) + len(data) > max_size:
                raise FileTooLarge()

            file_contents.extend(data)

        connection.getFile(
            share_name.strip(),
            "\\" + remote_path,
            collect_data
        )

        # Confirm that the complete file arrived.
        if len(file_contents) != file_size:
            raise IncompleteFileRead(
                f"Expected {file_size} bytes, "
                f"received {len(file_contents)} bytes."
            )

        # Convert bytes into readable text.
        try:
            text_content = file_contents.decode("utf-8")

        except UnicodeDecodeError:
            return {
                "path": remote_path,
                "status": "not_text",
                "matches": []
            }

        content_lower = text_content.lower()

        found_keywords = []

        for keyword in clean_keywords:
            if keyword.lower() in content_lower:
                found_keywords.append(keyword)

        overall_priority = get_overall_priority(found_keywords)

        return {
            "path": remote_path,
            "status": "scanned",
            "matches": found_keywords,
            "priority": overall_priority
        }

    except FileTooLarge:
        return {
            "path": remote_path,
            "status": "too_large",
            "matches": []
        }

    except Exception as error:
        return {
            "path": remote_path,
            "status": "error",
            "matches": [],
            "error": str(error)
        }


def scan_inventory_contents(
    connection,
    share_name,
    inventory,
    keywords,
    max_size=262144
):
    """
    Search supported files in a saved inventory.
    Return findings and investigation statistics.
    """

    results = []

    files_scanned = 0
    files_skipped = 0
    files_with_matches = 0
    files_with_errors = 0

    print("\n========== CONTENT INVESTIGATION ==========")

    if not isinstance(inventory, list):
        print("[-] Invalid inventory data.")

        return {
            "findings": results,
            "summary": {
                "files_scanned": 0,
                "files_skipped": 0,
                "files_with_matches": 0,
                "files_with_errors": 1
            }
        }

    if not isinstance(keywords, (list, tuple)):
        print("[-] Invalid keyword list.")
        return {
            "findings": results,
            "summary": {
                "files_scanned": 0,
                "files_skipped": 0,
                "files_with_matches": 0,
                "files_with_errors": 1
            }
        }

    clean_keywords = [
        keyword.strip()
        for keyword in keywords
        if isinstance(keyword, str) and keyword.strip()
    ]

    if not clean_keywords:
        print("[-] No valid search keywords supplied.")

        return {
            "findings": results,
            "summary": {
                "files_scanned": 0,
                "files_skipped": 0,
                "files_with_matches": 0,
                "files_with_errors": 0
            }
        }

    for item in inventory:

        if not isinstance(item, dict):
            files_with_errors += 1
            print("[!] Skipping invalid inventory entry.")
            continue

        if item.get("type") != "file":
            continue

        file_path = item.get("path")

        if not isinstance(file_path, str) or not file_path.strip():
            files_with_errors += 1
            print("[!] Skipping inventory entry with invalid file path.")
            continue

        result = search_remote_file(
            connection,
            share_name,
            file_path,
            clean_keywords,
            max_size=max_size
        )

        if result["status"] == "scanned":
            files_scanned += 1

            if result["matches"]:
                files_with_matches += 1
                results.append(result)

                print(
                    f"\n[!] [{result['priority']} PRIORITY] "
                    f"Potential match: {result['path']}"
                )

                for keyword in result["matches"]:
                    priority = get_keyword_priority(keyword)

                    print(
                        f"    Keyword: {keyword} ({priority})"
                    )

        elif result["status"] == "error":
            files_with_errors += 1
            print(f"[!] Could not inspect: {result['path']}")
            print(
                f"    Reason: "
                f"{result.get('error', 'Unknown error')}"
            )

        else:
            files_skipped += 1

    summary = {
        "files_scanned": files_scanned,
        "files_skipped": files_skipped,
        "files_with_matches": files_with_matches,
        "files_with_errors": files_with_errors
    }

    print("\n========== INVESTIGATION SUMMARY ==========")
    print(f"Files scanned:       {files_scanned}")
    print(f"Files skipped:       {files_skipped}")
    print(f"Files with matches:  {files_with_matches}")
    print(f"Files with errors:   {files_with_errors}")

    return {
        "findings": results,
        "summary": summary
    }
