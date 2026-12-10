
import os
import json
from datetime import datetime, timezone


MAX_DOWNLOAD_SIZE = 50 * 1024 * 1024  # 50 MB


class DownloadLimitExceeded(Exception):
    """Raised when a remote file exceeds the download limit."""
    pass


class IncompleteDownload(Exception):
    """Raised when fewer bytes arrive than the server reported."""
    pass


def write_audit_log(record):
    """
    Record a successful download in the local audit log.
    """

    os.makedirs("reports", exist_ok=True)

    log_path = os.path.join(
        "reports",
        "download_audit.jsonl"
    )

    with open(log_path, "a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


def download_remote_file(
    connection,
    server,
    share_name,
    remote_path,
    destination_dir
):
    """
    Download one selected file from an SMB share.

    Maximum download size: 50 MB.
    Existing local files will never be overwritten.
    """

    # Validate inputs.
    if connection is None:
        print("[-] No active SMB connection.")
        return None

    if not isinstance(server, str) or not server.strip():
        print("[-] Invalid server address.")
        return None

    if not isinstance(share_name, str) or not share_name.strip():
        print("[-] Invalid share name.")
        return None

    if not isinstance(remote_path, str):
        print("[-] Invalid remote file path.")
        return None

    if not isinstance(destination_dir, str) or not destination_dir.strip():
        print("[-] Invalid destination directory.")
        return None

    # Normalise and validate the remote path.
    remote_path = remote_path.replace("/", "\\").lstrip("\\")
    path_parts = remote_path.split("\\")

    if (
        not remote_path
        or any(part in ("", ".", "..") for part in path_parts)
    ):
        print("[-] Invalid remote file path.")
        return None

    filename = path_parts[-1]
    share_name = share_name.strip()

    try:
        # Check the remote file size before downloading.
        directory_parts = path_parts[:-1]

        if directory_parts:
            directory = "\\" + "\\".join(directory_parts + ["*"])
        else:
            directory = "\\*"

        entries = connection.listPath(share_name, directory)

        file_size = None

        for entry in entries:
            if (
                entry.get_longname() == filename
                and not entry.is_directory()
            ):
                file_size = entry.get_filesize()
                break

        if file_size is None:
            print("[-] Remote file not found.")
            return None

        if file_size < 0:
            print("[-] Invalid remote file size.")
            return None

        if file_size > MAX_DOWNLOAD_SIZE:
            print("[-] File exceeds the 50 MB download limit.")
            print(f"[!] Remote file size: {file_size} bytes.")
            return None

        os.makedirs(destination_dir, exist_ok=True)

        local_path = os.path.join(
            destination_dir,
            filename
        )

        bytes_downloaded = 0
        file_created = False

        try:
            with open(local_path, "xb") as local_file:
                file_created = True

                def save_data(data):
                    nonlocal bytes_downloaded

                    if bytes_downloaded + len(data) > MAX_DOWNLOAD_SIZE:
                        raise DownloadLimitExceeded()

                    local_file.write(data)
                    bytes_downloaded += len(data)

                connection.getFile(
                    share_name,
                    "\\" + remote_path,
                    save_data
                )

                # Confirm that the complete file arrived.
                if bytes_downloaded != file_size:
                    raise IncompleteDownload(
                        f"Expected {file_size} bytes, "
                        f"received {bytes_downloaded} bytes."
                    )

        except Exception:
            if file_created and os.path.exists(local_path):
                os.remove(local_path)

            raise

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "server": server,
            "share": share_name,
            "remote_path": remote_path,
            "local_path": os.path.abspath(local_path),
            "bytes_downloaded": bytes_downloaded,
            "status": "success"
        }

        print("\n[+] Download successful!")
        print(f"    File: {filename}")
        print(f"    Size: {bytes_downloaded} bytes")
        print(f"    Saved to: {local_path}")

        # Logging failure should not misrepresent the download itself.
        try:
            write_audit_log(record)
            print("[+] Download recorded in audit log.")

        except Exception as error:
            print(
                "[!] File downloaded successfully, "
                f"but audit logging failed: {error}"
            )

        return record

    except FileExistsError:
        print("[-] A file with that name already exists locally.")
        print("[!] No existing file was overwritten.")

    except DownloadLimitExceeded:
        print("[-] Download stopped: file exceeded the 50 MB limit.")

    except IncompleteDownload as error:
        print(f"[-] Download incomplete: {error}")

    except Exception as error:
        print(f"[-] Download failed: {error}")

    return None
