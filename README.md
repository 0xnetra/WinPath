***** Disclaimer
WinPath was developed as a personal project to build practical skills in Python programming, SMB network operations and cybersecurity. Please read Screenshots folder with matching numbers with the section that you are reading


WinPath - Linux SMB Share Auditor 
WinPath is a Python-based tool designed to automate the investigation of SMB Network shares. It connects to an SMB server and is able to scan accessible files, create searchable inventories and helps identify potentially sensitive information

The purpose of the creation of this tool was to make SMB Share investigations easier and less tedious. WinPath does this by reducing the need to manually browse directories and files, organise discovered files into a searchable inventory and also helps identify potentially sensitive information during authorised security assessments

The features that are implemented in this tool are as follows: 
- SMB connection: Connects to SMB servers using anonymous or authenticated access
- Share discovery: Lists available SMB shares
- Recursive scanning: Scans directories and subdirectories
- File classification: Classifies file based on their extensions
- JSON inventory: Saves scan results for later investigation
- File searching: Searches by filename, extension, catagory, path, size and modification date
- Combined filtering: Applies multiple search conditions together
- Remote file preview: Previews supported text files without downloading them
- Content investigation: Searches files for keywords associated with credentials, configurations and backups
- Priority classification: Assigns High, Medium or Low priorities to keyword matches
- Investigation reports: Saves findings and summaries as JSON reports
- Selective downloading: Downloads selected files with size limits and overwrite protection
- Download auditing: Records successful downloads in a JSON lines audit log


Technologies that were used to develop WinPath are as follows:
- Python: Main programming language
- Impacket: SMB connections and file operations
- Kali linux: development and testing environment
- Samba: Local SMB testing server
- JSON: Inventory and investigation reports
- unittest: Automated testing

Installation:
Requirements
- Kali Linux or another Linux distribution
- Python 3
- Git.
- An SMB server to connect to.
- Network access to the SMB server

1. Clone the repository
git clone https://github.com/YOUR-USERNAME/WinPath.git
cd WinPath 

2. Create a virtual environment
python3 -m venv .venv

3. Activate the virtual environment
source .venv/bin/activate

4. Install dependencies
pip install -r requirements.txt

5. Run WinPath
python src/main.py


How to use WinPath:
In the WinPath main menu, there are 6 options that you can select by selecting numbers 1-6. 

Option 1: Scan a new SMB share - After entering target IP and username, It provides a list of Available SMB shares, you can then investigate the listed shares by typing the name of the share 
![SMB Share Scan](screenshots/(1)%20Scan%20a%20new%20SMB%20share.png) 


WinPath then scans the share that you have selected. I have implemented Recursive scanning at this step so it is easier for the user to see everything. without needing to manually search each directory. WinPath also shows a summary of the scan, displaying the number of directories and files while also saving the inventory to a JSON file 
![Recursive Scanning](screenshots/(2)%20Recursive%20scanning.png) 


Option 2: Investigate saved inventory - The user is able to use 7 menu options that show different ways to filter the saved JSON file that was gathered by Option 1
![Investigate Saved Inventory](screenshots/(3)%20Investigate%20saved%20inventory.png)


Option 3: Remote File Preview - Using the same JSON file that was gathered in Option 1 the user is able to read what is in a selected file
![Remote File Preview](screenshots/(4)%20Remote%20File%20Preview.png)


Option 4: Content Investigation - The User is presented with 4 menu options and these options have specific keywords that you can search that could potentially be in the files that are in the JSON file that was generated originally and also having the option to make up a custom wordlist using Custom Investigation. WinPath then catagorises  files that have potential matching words with a priority order also providing a summary and a saved report of the searches. An example is shown
![Content Investigation](screenshots/(5)%20Content%20Investigation.png)


Option 5: Download a Selected File - Using the Original JSON file, the user is able to pick what files that they want to download. It then asks a series of questions as shown in the image. A download audit log is also saved locally
![Selective File Download](screenshots/(6)%20Selective%20File%20Download.png)

Option 6: Exit - Closes WinPath and returns user to the terminal


Security considerations and limitations
WinPath was designed for authorised SMB security assessments. It does not store login passwords in inventory files
File classifications are based on extensions and are not guaranteed to be accurate
Keyword  matches indicated potential findings not confirmed exposed credentials
Does not perform full NTFS permission or ACL analysis
inventory information reflects the time of the scan and may become outdated
Remote file preview and content investigation have size limits


Testing
WinPath has an automated test suite
python -m unittest discover -s tests -v was used to conduct tests. The current suite contains 32 automated tests all passing

Future improvements 
- Improved investigation reporting
- Additional Security assessment capabilities
- More advanced file analysis

GitHub user: 0xnetra      
- AI Tools were used in development to assist in the creation of WinPath
