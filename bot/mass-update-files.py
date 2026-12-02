import pywikibot, argparse, sys, os.path, json

"""
This script updates files on wiki, overwriting their descriptions; redirects are
always skipped. Arguments:
--file: JSON file with list of files to update, see below for a sample.
--summary: message to show as edit summary (optional).

Here is sample content of JSON input file; it is the output of scripts such as
pkimgs/sprelli.py and pkimgs/pokeartwork.py
[
    {
        "file": "Sprnbm0181.png",
        "desc": "{{sprello|ndex=0181|...}}"
    },
    {
        "file": "Sprnbm0387.png",
        "desc": "{{sprello|ndex=0387|...}}"
    },
    ...
]
"""


# if file does not exist or is a redirect, skip it
def check_wiki_file(file_page):
    if not file_page.exists():
        print(f"File not found on wiki, skipping it: {file_page.title()}")
        skip = True
    elif file_page.text.startswith("#RINVIA") or file_page.text.startswith("#REDIRECT"):
        print(f"File is a redirect, skipping it: {file_page.title()}")
        skip = True
    else:
        skip = False
    return skip


# main function
def main():
    # parse arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="")
    parser.add_argument("--summary", default="Bot: updating files")
    args = parser.parse_args()
    # check arguments
    if not os.path.isfile(args.file):
        sys.exit(f'Error: cannot find input file "{args.file}"')
    # read input file and setup other stuff
    with open(args.file, "r") as file:
        updates = json.load(file)
    site = pywikibot.Site()
    # update all files on wiki
    for update in updates:
        if not update.get("file", None) or not update.get("desc", None):
            print(f"Skipping item because of missing/empty field(s): {update}")
            continue
        file_name = update["file"]
        file_desc = update["desc"]
        # check if file exists on site and is not a redirect
        file_page = pywikibot.Page(site, f"File:{file_name}")
        skip = check_wiki_file(file_page)
        if not skip:
            # check if file already has desired description
            if file_page.text.strip() == file_desc.strip():
                print(f"File already has desired description, skipping it: {file_page.title()}")  # fmt: skip
            else:
                file_page.text = file_desc
                file_page.save(args.summary)


# invoke main function
if __name__ == "__main__":
    main()
