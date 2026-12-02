import pywikibot, argparse, sys, subprocess, os.path, json

"""
This script uploads local files to wiki, each one with provided description. Arguments:
--file: JSON file with list of files to upload, see below for a sample.
--dir: path of directory where files are located.
--method: upload method, can be "PWB" or "API" (case insensitive, default "API").
--pwb: path of pwb.py (optional, pass it only if needed).
--redirects: "skip" to skip pages that already exist as redirects, "overwrite" to
delete them and upload files (default "skip").
--existing: "skip" to skip pages that already exist as actual files, "overwrite"
to overwrite them (default "skip").
--summary: message to show as upload summary (optional).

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


# Locate pwb.py. It sits at the root of a pywikibot checkout: normally that is
# the working directory (the scripts are symlinked into scripts/userscripts/ by
# create-symlinks.sh), but it may also be an ancestor of the working directory
# or of this script. An explicit path can be given with --pwb, or through the
# PYWIKIBOT_DIR environment variable.
def find_pwb():
    starts = [
        os.environ.get("PYWIKIBOT_DIR"),
        os.getcwd(),
        os.path.dirname(os.path.realpath(__file__)),
    ]
    for start in starts:
        if not start:
            continue
        folder = os.path.abspath(start)
        while True:
            candidate = os.path.join(folder, "pwb.py")
            if os.path.isfile(candidate):
                return candidate
            parent = os.path.dirname(folder)
            if parent == folder:  # reached the filesystem root
                break
            folder = parent
    return None


# Upload a file using pwb.py: invokes upload.py in scripts/
def upload_pwb(file_path, text, summary, pwb_script):
    summary = summary.replace('"', '\\"')  # TODO: check if this is actually needed
    subprocess.run(
        [
            sys.executable,
            pwb_script,
            "upload",
            "-keep",
            "-noverify",
            "-ignorewarn",
            "-abortonwarn:exists",
            f"-summary:{summary}",  # TODO: check if quotes are needed
            file_path,
            text,
        ],
        cwd=os.path.dirname(pwb_script),
    )


# Method for when pwb.py is not available (for example pywikibot installed as
# a package with pip): pywikibot's own upload API, mirroring the options used
# for the pwb.py call. Returns True if the file was uploaded.
def upload_api(file_path, text, summary, site):
    file_name = os.path.basename(file_path)
    page = pywikibot.FilePage(site, f"File:{file_name}")
    kwargs = {
        "source_filename": file_path,
        "text": text,
        "ignore_warnings": True,
    }
    try:
        # pywikibot >= 11.8 renamed the parameter "comment" to "summary"
        try:
            return site.upload(page, summary=summary, **kwargs)
        except TypeError:
            return site.upload(page, comment=summary, **kwargs)
    except Exception as exc:
        print(f"Failed to upload {file_name}: {exc}")
        return False


# main function
def main():
    # parse arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="")
    parser.add_argument("--dir", default="")
    parser.add_argument("--method", default="API")
    parser.add_argument("--pwb", default="")
    parser.add_argument("--redirects", default="skip")
    parser.add_argument("--existing", default="skip")
    parser.add_argument("--summary", default="Bot: uploading images")
    args = parser.parse_args()
    # check arguments
    if not os.path.isfile(args.file):
        sys.exit(f'Error: cannot find input file "{args.file}"')
    if not os.path.isdir(args.dir):
        sys.exit(f'Error: cannot find directory "{args.dir}"')
    upload_method = args.method.strip().lower()
    if upload_method not in ["pwb", "api"]:
        sys.exit(f'Error: upload method "{args.method}" not recognized!')
    redirects_action = args.redirects.strip().lower()
    if redirects_action not in ["skip", "overwrite"]:
        sys.exit(f'Error: redirects action "{args.redirects}" not recognized!')
    overwrite_redirects = redirects_action == "overwrite"
    existing_action = args.existing.strip().lower()
    if existing_action not in ["skip", "overwrite"]:
        sys.exit(f'Error: existing files action "{args.existing}" not recognized!')
    overwrite_existing = existing_action == "overwrite"
    # read input file and setup other stuff
    with open(args.file, "r") as file:
        uploads = json.load(file)
    files_dir = os.path.abspath(args.dir)
    site = pywikibot.Site()
    if upload_method == "pwb":
        pwb_script = args.pwb or find_pwb()
    # process all items
    for upload in uploads:
        if not upload.get("file", None) or not upload.get("desc", None):
            print(f"Skipping item because of missing/empty field(s): {upload}")
            continue
        file_name = upload["file"]
        file_path = os.path.join(files_dir, file_name)
        file_desc = upload["desc"]
        # check if local file exists
        if not os.path.isfile(file_path):
            print(f"Warning: skipping not found file {file_path}")
            continue
        # check if file already exists on site and if it is a redirect
        page = pywikibot.Page(site, f"File:{file_name}")
        if page.exists():
            if page.text.startswith("#RINVIA") or page.text.startswith("#REDIRECT"):  # fmt: skip
                if overwrite_redirects:
                    print(f"Bot: deleting redirect to upload actual image: {file_name} > {page.text}")  # fmt: skip
                    page.delete(f"Bot: deleting redirect to upload actual image")
                else:
                    print(f"Skipping existing redirect {file_name}")
                    continue
            else:
                if overwrite_existing:
                    print(f"Overwriting existing file {file_name}")
                else:
                    print(f"Skipping existing file {file_name}")
                    continue
        # upload file using specified method
        if upload_method == "pwb":
            upload_pwb(file_path, file_desc, args.summary, pwb_script)
        elif upload_method == "api":
            upload_api(file_path, file_desc, args.summary, site)


# invoke main function
if __name__ == "__main__":
    main()
