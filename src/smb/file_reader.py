
class PreviewLimitExceeded(Exception):
    """Raised when a remote file exceeds the preview limit."""
    pass


def preview_remote_file(
    connection,
    share_name,
    remote_path,
    max_size=10240
):
    """
    Preview a remote text file from an SMB share.
    Default preview limit: 10 KB.
    """

    # Validate connection and inputs.
    if connection is None:
        print("[-] No active SMB connection.")
        return

    if not isinstance(share_name, str) or not share_name.strip():
        print("[-] Invalid share name.")
        return

    if not isinstance(remote_path, str):
        print("[-] Invalid remote file path.")
        return

    if (
        isinstance(max_size, bool)
        or not isinstance(max_size, int)
        or max_size <= 0
    ):
        print("[-] Preview limit must be a positive integer.")
        return

    try:
        # Normalise and validate the remote path.
        remote_path = remote_path.replace("/", "\\").lstrip("\\")
        path_parts = remote_path.split("\\")

        if (
            not remote_path
            or any(part in ("", ".", "..") for part in path_parts)
        ):
            print("[-] Invalid remote file path.")
            return

        filename = path_parts[-1]
        directory_parts = path_parts[:-1]

        # Locate the file and retrieve its size.
        if directory_parts:
            directory = "\\" + "\\".join(directory_parts + ["*"])
        else:
            directory = "\\*"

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
            print("[-] File not found in the specified directory.")
            return

        # Check the size before reading.
        if file_size > max_size:
            print(
                f"[-] File is too large to preview "
                f"({file_size} bytes)."
            )
            print(f"[!] Preview limit: {max_size} bytes.")
            return

        # Collect the remote file contents.
        file_contents = bytearray()

        def collect_data(data):
            if len(file_contents) + len(data) > max_size:
                raise PreviewLimitExceeded()

            file_contents.extend(data)

        connection.getFile(
            share_name.strip(),
            "\\" + remote_path,
            collect_data
        )

        # Convert bytes into readable text.
        try:
            text_content = file_contents.decode("utf-8")

        except UnicodeDecodeError:
            print("[-] This file does not appear to be UTF-8 text.")
            return

        print("\n========== FILE PREVIEW ==========")
        print(f"File: {remote_path}")
        print("----------------------------------")
        print(text_content)
        print("----------------------------------")
        print("[+] Preview complete.")

    except PreviewLimitExceeded:
        print("[-] File exceeded the preview limit while being read.")

    except Exception as error:
        print(f"[-] Could not read remote file: {error}")
