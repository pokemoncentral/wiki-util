import pywikibot, argparse, json, re, os, os.path, sys, mwparserfromhell
from pywikibot import pagegenerators


# get img data as a dict with fields and their values (initialized as empty)
def get_img_data(img, fields, game_data):
    # initialize empty dict with all fields as keys and null values
    img_data = {field: "" for field in fields}
    # loop over fields to retrieve their values
    for field in fields:
        # check if field value is fixed
        if game_data.get(field, None):
            img_data[field] = game_data[field]
        # check if field value is a boolean based on a pattern
        elif game_data.get(f"{field}-pattern-flag", None):
            if re.search(game_data[f"{field}-pattern-flag"], img):
                img_data[field] = "yes"
            else:
                img_data[field] = "no"
        # check if field value is determined by matching pattern and is directly specified
        elif game_data.get(f"{field}-pattern-value", None):
            for pattern in game_data[f"{field}-pattern-value"]:
                if re.search(pattern, img):
                    img_data[field] = game_data[f"{field}-pattern-value"][pattern]
                    break
        # check if field value is determined by matching pattern and is a matching group
        elif game_data.get(f"{field}-pattern-group", None):
            for pattern in game_data[f"{field}-pattern-group"]:
                if re.search(pattern, img):
                    img_data[field] = re.search(pattern, img).group(
                        game_data[f"{field}-pattern-group"][pattern]
                    )
                    break
        # check if no value was found and a fallback value is specified
        if not img_data[field] and game_data.get(f"{field}-fallback", None):
            img_data[field] = game_data[f"{field}-fallback"]
        # fill altform
        if re.search(r"\d{4}[A-Z]\w*", img_data["ndex"]):
            img_data["altform"] = "yes"
        else:
            img_data["altform"] = "no"
    return img_data


# get existing credits from page, or empty string if missing
def get_existing_credits(page_text):
    if "{{credits|" in page_text.lower():
        file_page_wikicode = mwparserfromhell.parse(page_text)
        credits_template = file_page_wikicode.filter_templates()[0]
        existing_credits = credits_template.get("credits").value
        existing_credits = str(existing_credits).replace("{{Credits|", "{{credits|")
    else:
        existing_credits = ""
    return existing_credits


# check if all mandatory fields have a value, in that case build {{sprello|...}}
def build_img_template(img_data, mandatory_fields, credits, img):
    if any(not img_data[field] for field in mandatory_fields):
        print(f"Not all mandatory fields found for image {img}")
        img_template = ""
    else:
        img_template = "{{sprello"
        for field, value in img_data.items():
            if value:
                img_template += f"|{field}={value}"
        if credits:
            img_template += f"|credits={credits}"
        img_template += "}}"
    return img_template


# main function
def main():
    site = pywikibot.Site()
    # parse arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/pokepages-utils/sprelli-data.json")
    parser.add_argument("--dir", default="")
    parser.add_argument("--cat", default="")
    parser.add_argument("--game", default="")
    parser.add_argument("--credits", default="")
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    # check arguments
    if args.dir and not os.path.isdir(args.dir):
        sys.exit(f"Error: cannot find directory {args.dir}")
    if not os.path.isfile(args.input):
        sys.exit(f"Error: cannot find input file {args.input}")
    if not args.output:
        sys.exit("Error: output file must be specified")
    # read input file
    with open(args.input, "r") as file:
        data = json.load(file)
    fields = data["fields"]
    mandatory_fields = data["mandatory-fields"]
    game = args.game.strip().lower()
    game_data = data.get(game, None)
    if not game_data:
        game_data = data["spinoff"].get(game, None)
    if not game_data:
        sys.exit(f"Error: cannot find game '{args.game}' in input file {args.input}")
    # create directory with output file and initialize output data
    if not os.path.isdir(os.path.dirname(args.output)):
        os.mkdir(os.path.dirname(args.output))
    output_data = []
    # if a directory is specified, get all files inside it; credits may be
    # provided via input argument
    if args.dir:
        imgs = sorted(os.listdir(args.dir))
        input_pairs = [[img, args.credits] for img in imgs]
    # if a category is specified, process all its images; existing credits are
    # kept, unless input argument is provided, in that case they are overridden
    elif args.cat:
        cat = pywikibot.Category(site, f"Categoria:{args.cat}")
        pages = pagegenerators.CategorizedPageGenerator(cat, recurse=True)
        input_pairs = []
        for page in pages:
            img = page.title().replace("File:", "")
            if args.credits:
                page_credits = args.credits
            else:
                page_credits = get_existing_credits(page.text)
            input_pairs.append([img, page_credits])
    # process all images
    for img, credits in input_pairs:
        img_data = get_img_data(img, fields, game_data)
        img_template = build_img_template(img_data, mandatory_fields, credits, img)
        output_data.append({"file": img, "desc": img_template})
    with open(args.output, "w") as file:
        json.dump(output_data, file, indent=4, ensure_ascii=False)
    print(f"Output saved to file {args.output}")


# invoke main function
if __name__ == "__main__":
    main()
