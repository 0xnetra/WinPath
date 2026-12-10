
def discover_shares(connection):
    """
    Discover and display SMB shares available to the
    authenticated user.
    """

    try:
        shares = connection.listShares()

        if not shares:
            print("[-] No SMB shares were returned.")
            return []

        print("\n[+] Available SMB shares:")

        for share in shares:
            share_name = share["shi1_netname"].rstrip("\x00")

            if share_name:
                print(f"    {share_name}")

        return shares

    except Exception as error:
        print(f"[-] Could not discover shares: {error}")
        return []
