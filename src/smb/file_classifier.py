
import os


FILE_CATEGORIES = {
    "Documents": [".txt", ".doc", ".docx", ".pdf", ".rtf"],
    "Spreadsheets": [".xls", ".xlsx", ".csv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Configuration": [".ini", ".conf", ".cfg", ".env", ".yaml", ".yml"],
    "Databases": [".sql", ".db", ".sqlite"],
    "Scripts": [".py", ".ps1", ".bat", ".sh"],
    "Executables": [".exe", ".dll", ".msi"],
}


def classify_file(filename):
    """
    Identify a file's category based on its extension.
    """

    extension = os.path.splitext(filename)[1].lower()

    for category, extensions in FILE_CATEGORIES.items():
        if extension in extensions:
            return category

    return "Unknown"
