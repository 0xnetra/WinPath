
import json
from datetime import datetime


def load_inventory(filepath, include_metadata=False):
    """
    Load a previously saved JSON inventory.

    Supports both legacy list inventories and
    newer inventories containing connection metadata.
    """

    try:
        with open(filepath, "r", encoding="utf-8") as file:
            data = json.load(file)

        metadata = {}

        if isinstance(data, dict):
            results = data.get("files")

            metadata = {
                "server": data.get("server"),
                "share": data.get("share"),
                "scanned_at": data.get("scanned_at")
            }

        elif isinstance(data, list):
            results = data

        else:
            print("[-] Invalid inventory format.")
            return ([], {}) if include_metadata else []

        if not isinstance(results, list):
            print("[-] Invalid inventory file records.")
            return ([], {}) if include_metadata else []

        if not all(isinstance(item, dict) for item in results):
            print("[-] Inventory contains invalid records.")
            return ([], {}) if include_metadata else []

        if include_metadata:
            return results, metadata

        return results

    except FileNotFoundError:
        print(f"[-] Inventory file not found: {filepath}")

    except json.JSONDecodeError:
        print("[-] The inventory file contains invalid JSON.")

    except OSError as error:
        print(f"[-] Could not read inventory: {error}")

    return ([], {}) if include_metadata else []


def _parse_date_range(start_date, end_date):
    """
    Validate and convert optional date range values.
    """

    try:
        if start_date:
            start_date = datetime.strptime(
                start_date, "%Y-%m-%d"
            ).date()

        if end_date:
            end_date = datetime.strptime(
                end_date, "%Y-%m-%d"
            ).date()

    except ValueError:
        print("[-] Invalid date. Use YYYY-MM-DD format.")
        return None, None, False

    if start_date and end_date and start_date > end_date:
        print("[-] Start date cannot be later than end date.")
        return None, None, False

    return start_date, end_date, True


def search_inventory(results, keyword=None, extension=None, category=None):
    """
    Search saved inventory records using optional filters.
    """

    matches = []

    if extension:
        extension = extension.lower().strip()

        if not extension.startswith("."):
            extension = "." + extension

    for item in results:

        if item.get("type") != "file":
            continue

        if keyword and keyword.lower() not in item.get("name", "").lower():
            continue

        if extension and item.get("extension") != extension:
            continue

        if category and item.get("category", "").lower() != category.lower():
            continue

        matches.append(item)

    return matches


def search_by_extension(results, extension):
    """
    Find all files matching a specific extension.
    """

    matches = []

    extension = extension.lower().strip()

    if not extension.startswith("."):
        extension = "." + extension

    for item in results:

        if item.get("type") != "file":
            continue

        if item.get("extension") == extension:
            matches.append(item)

    return matches


def search_by_path(results, path_keyword):
    """
    Find files whose directory path contains the given keyword.
    """

    matches = []

    path_keyword = path_keyword.lower().strip().replace("/", "\\")

    for item in results:

        if item.get("type") != "file":
            continue

        file_path = item.get("path", "").lower().replace("/", "\\")

        if path_keyword in file_path:
            matches.append(item)

    return matches


def search_by_size(results, min_size=None, max_size=None):
    """
    Find files within a specified size range.
    Sizes are measured in bytes.
    """

    matches = []

    if min_size is not None and max_size is not None:
        if min_size > max_size:
            print("[-] Minimum size cannot exceed maximum size.")
            return []

    for item in results:

        if item.get("type") != "file":
            continue

        file_size = item.get("size")

        if not isinstance(file_size, (int, float)):
            continue

        if min_size is not None and file_size < min_size:
            continue

        if max_size is not None and file_size > max_size:
            continue

        matches.append(item)

    return matches


def search_by_modified_date(results, start_date=None, end_date=None):
    """
    Find files within a specified modification date range.
    Dates must use YYYY-MM-DD format.
    """

    matches = []

    start_date, end_date, valid = _parse_date_range(
        start_date, end_date
    )

    if not valid:
        return []

    for item in results:

        if item.get("type") != "file":
            continue

        modified = item.get("modified")

        if not modified:
            continue

        try:
            modified_date = datetime.fromisoformat(
                modified
            ).date()

        except (ValueError, TypeError):
            continue

        if start_date and modified_date < start_date:
            continue

        if end_date and modified_date > end_date:
            continue

        matches.append(item)

    return matches


def filter_inventory(
    results,
    keyword=None,
    extension=None,
    category=None,
    path_keyword=None,
    min_size=None,
    max_size=None,
    start_date=None,
    end_date=None
):
    """
    Apply multiple filters to an inventory.
    Every supplied filter must match.
    """

    matches = []

    if extension:
        extension = extension.lower().strip()

        if not extension.startswith("."):
            extension = "." + extension

    if path_keyword:
        path_keyword = path_keyword.lower().strip().replace("/", "\\")

    start_date, end_date, valid = _parse_date_range(
        start_date, end_date
    )

    if not valid:
        return []

    if min_size is not None and max_size is not None:
        if min_size > max_size:
            print("[-] Minimum size cannot exceed maximum size.")
            return []

    for item in results:

        if item.get("type") != "file":
            continue

        if keyword and keyword.lower() not in item.get("name", "").lower():
            continue

        if extension and item.get("extension") != extension:
            continue

        if category and item.get("category", "").lower() != category.lower():
            continue

        if path_keyword and path_keyword not in item.get("path", "").lower().replace("/", "\\"):
            continue

        file_size = item.get("size")

        if not isinstance(file_size, (int, float)):
            continue

        if min_size is not None and file_size < min_size:
            continue

        if max_size is not None and file_size > max_size:
            continue

        modified = item.get("modified")

        if start_date or end_date:

            if not modified:
                continue

            try:
                modified_date = datetime.fromisoformat(
                    modified
                ).date()

            except (ValueError, TypeError):
                continue

            if start_date and modified_date < start_date:
                continue

            if end_date and modified_date > end_date:
                continue

        matches.append(item)

    return matches
