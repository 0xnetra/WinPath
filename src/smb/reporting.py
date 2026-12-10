
import json
import os
import re
from datetime import datetime, timezone


def save_investigation_report(
    server,
    share_name,
    profile_name,
    keywords,
    findings,
    summary
):
    """
    Save content investigation results as a JSON report.
    """

    # Validate report inputs.
    if not isinstance(server, str) or not server.strip():
        print("[-] Invalid server address.")
        return None

    if not isinstance(share_name, str) or not share_name.strip():
        print("[-] Invalid share name.")
        return None

    if not isinstance(profile_name, str) or not profile_name.strip():
        print("[-] Invalid investigation profile.")
        return None

    if not isinstance(keywords, list):
        print("[-] Invalid keyword data.")
        return None

    # Accept both ordinary findings lists and priority-grouped dictionaries.
    if not isinstance(findings, (list, dict)):
        print("[-] Invalid findings data.")
        return None

    if not isinstance(summary, dict):
        print("[-] Invalid investigation summary.")
        return None

    timestamp = datetime.now(timezone.utc)

    report = {
        "report_type": "WinPath Content Investigation",
        "created_at": timestamp.isoformat(),
        "target": server.strip(),
        "share": share_name.strip(),
        "profile": profile_name.strip(),
        "keywords": keywords,
        "summary": summary,
        "findings": findings
    }

    # Make the share name safe for use in a filename.
    safe_share_name = re.sub(
        r"[^A-Za-z0-9_.-]",
        "_",
        share_name.strip()
    )

    filename = (
        f"WinPath_{safe_share_name}_investigation_"
        f"{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"
    )

    filepath = os.path.join("reports", filename)

    try:
        os.makedirs("reports", exist_ok=True)

        with open(filepath, "x", encoding="utf-8") as file:
            json.dump(report, file, indent=4)

        print(f"\n[+] Investigation report saved to: {filepath}")

        return filepath

    except OSError as error:
        print(f"[-] Could not save investigation report: {error}")
        return None
