# Duplicate Listing Finder (beginner friendly)
# Idea: read each title, pull out the product details,
# and put listings with the SAME details in the same group.

import csv
import difflib
import re

# Correct spellings. Used to fix typos like "smartphoen".
WORDS = """smartphone earbuds wireless headphones bluetooth bottle insulated water running
shoes shoe laptop backpack bedsheet pillow covers cotton classic electric kettle mixer grinder
jars induction cooktop fryer crisp smartwatch fitness band mouse power bank smartbulb trekline
nexa zentro auralis kairo volta lumio hydra pristine clickr snuggle""".split()

# Product models. Each line is a search pattern.
# "( pro)?" means the word "pro" may or may not be there.
MODELS = [
    "p[78]( pro)?", "note 11( pro)?", "z(5s|5|6)", "buds [34]( lite)?", "bass [57]00",
    "voyager (35|45)", "runner [45]", "trail 2", "m[23]00", "powergo( slim)?",
    "vision (32|43|55)", "smartbulb", "band 5", "fit [23]( max)?", "water bottle",
    "bedsheet", "air fryer", "kettle", "cooktop", "mixie (pro|lite)",
]

# Longer colour names come first, so "light blue" is found before "blue".
COLOURS = [
    "midnight black", "matte black", "ocean blue", "light blue", "sky blue", "mint green",
    "rose gold", "pink gold", "black", "blue", "green", "silver", "graphite", "white",
    "lavender", "pink", "olive", "maroon", "grey", "navy", "indigo", "teal", "red",
]

# Different names that we treat as the same colour.
SAME_COLOUR = {
    "midnight black": "black", "matte black": "black", "ocean blue": "blue",
    "sky blue": "light blue", "mint green": "green",
}


def clean(text):
    """Make text small, remove sales words and fix typos."""
    text = text.lower()
    for phrase in ["1 year warranty", "latest 2026 model", "100% genuine"]:
        text = text.replace(phrase, " ")

    for word in re.findall("[a-z]+", text):
        if len(word) >= 4 and word not in WORDS:
            close = difflib.get_close_matches(word, WORDS, n=1, cutoff=0.85)
            if close:
                text = re.sub(rf"\b{word}\b", close[0], text)
    return text


def find(pattern, text):
    """Return the first number or word matched inside ( ), or None."""
    result = re.search(pattern, text)
    if result:
        return result.group(1)
    return None


def find_model(text):
    for pattern in MODELS:
        result = re.search(rf"\b{pattern}\b", text)
        if result:
            model = result.group()
            break
    else:
        return None  # no model found

    # "P7 Ultra" must not be treated as "P7"
    if "mixer" not in text:
        for word in ["pro", "max", "lite", "plus", "ultra", "mini", "neo"]:
            if re.search(rf"\b{word}\b", text) and word not in model.split():
                return None

    if "case compatible" in text:
        return "case for " + model
    return model


def find_colour(text):
    """Return (colour, name written in the listing)."""
    for name in COLOURS:
        if re.search(rf"\b{name}\b", text):
            return SAME_COLOUR.get(name, name), name
    return None, None


def needed_details(model):
    """Which details must match for this type of product?"""
    if model.startswith(("p7", "p8", "note", "z5", "z6")):   # phones
        return ["ram", "storage", "colour"]
    if model.startswith(("runner", "trail")):                # shoes
        return ["size", "colour"]
    if model.startswith("powergo"):                          # power banks
        return ["capacity", "colour"]
    if model.startswith("fit"):                              # smartwatches
        return ["mm", "colour"]
    if model.startswith("bedsheet"):
        return ["bed", "colour"]
    if model.startswith("air"):                              # air fryers
        return ["litres", "colour"]
    if model.startswith("kettle"):
        return ["litres"]
    if model.startswith(("smartbulb", "cooktop", "mixie")):
        return ["watt"]
    if model.startswith(("vision", "case")):                 # TVs and phone cases
        return []
    return ["colour"]                                        # everything else


def read_details(row):
    """Turn one listing into a dictionary of product details."""
    text = clean(row["title"] + " ; " + row["details"])
    colour, shade = find_colour(text)

    details = {
        "brand": row["brand"].lower(),
        "model": find_model(text),
        "condition": "new",
        "pack": "1",
        "colour": colour,
        "shade": shade,
        "size": find(r"\buk (\d+)\b", text),
        "capacity": find(r"\b(\d+) ?mah\b", text),
        "watt": find(r"\b(\d+) ?(?:w|watt)\b", text),
        "mm": find(r"\b(\d+) ?mm\b", text),
        "bed": find(r"\b(king|double)\b", text),
        "ram": None,
        "storage": None,
        "litres": None,
    }

    if "renewed" in text or "refurbished" in text:
        details["condition"] = "renewed"
    if "pack of 2" in text or "set of 2" in text:
        details["pack"] = "2"

    # Phone memory: "8gb ram, 256gb storage" or "8gb/256gb"
    memory = re.search(r"(\d+) ?gb ram,? (\d+) ?gb storage", text)
    if not memory:
        memory = re.search(r"(\d+) ?gb ?[/+ ] ?(\d+) ?gb", text)
    if memory:
        details["ram"], details["storage"] = memory.groups()

    # Change everything to litres, so 750ml becomes 0.75
    volume = re.search(r"\b(\d+(?:\.\d+)?) ?(ml|l)\b", text)
    if volume:
        number = float(volume.group(1))
        if volume.group(2) == "ml":
            number = number / 1000
        details["litres"] = str(number)

    return details


def make_groups(rows):
    groups = {}   # key = product details, value = list of listings
    shades = {}   # key = product details, value = colour names seen

    for row in rows:
        details = read_details(row)
        model = details["model"]

        missing = model is None
        if not missing:
            needed = needed_details(model)
            missing = any(details[name] is None for name in needed)

        if missing:
            key = ("needs review", row["id"])   # keep it alone, do not guess
        else:
            names = ["brand", "model", "condition", "pack"] + needed
            key = tuple(details[name] for name in names)

        if key not in groups:
            groups[key] = []
            shades[key] = set()
        groups[key].append(row)
        shades[key].add(details["shade"])

    return groups, shades


def main():
    with open("listings.csv", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    groups, shades = make_groups(rows)

    big_groups = 0
    medium = 0
    review = 0

    with open("groups.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["group", "id", "confidence", "price", "title"])

        for number, (key, listings) in enumerate(groups.items(), start=1):
            if key[0] == "needs review":
                confidence = "low"
                review += 1
            elif len(shades[key]) > 1:
                confidence = "medium"   # we joined two colour names
            else:
                confidence = "high"

            if len(listings) > 1:
                big_groups += 1
                if confidence == "medium":
                    medium += 1

            for row in listings:
                writer.writerow([number, row["id"], confidence, row["price"], row["title"]])

    print("Total listings:", len(rows))
    print("Distinct products:", len(groups))
    print("Groups with more than 1 listing:", big_groups)
    print("  High confidence:", big_groups - medium)
    print("  Medium confidence:", medium)
    print("Need review:", review)


if __name__ == "__main__":
    main()
