# Duplicate Listing Finder

Groups marketplace listings that are the same product.

## Data
`listings.csv` contains 500 listings from different sellers, one per row.
The file is UTF-8 and uses standard CSV quoting.

| Column | Meaning |
|---|---|
| id | Listing number, for example L-001 |
| seller | Seller name |
| brand | Brand as entered by the seller |
| category | Category as entered by the seller |
| title | Listing title as typed by the seller |
| details | Extra details entered by the seller (can be empty) |
| price | Price in rupees |

## How to run
Needs Python 3.8 or newer. No extra libraries. Run inside the project folder:

    python matcher_simple.py

## Output
- `groups.csv`: one row per listing with `id, group_id`. Listings of the same product share a
  group_id. A listing with no duplicate gets its own.
- `confidence.csv`: the confidence (high, medium, low) for each listing.

## Result on the 500 listings
- Distinct products: **167**
- Groups with more than one listing: **126** (103 high confidence, 23 medium)
- Listings needing review: **0**

Confidence comes from rules. It is not measured accuracy, because there is no labelled answer set.

## How it works
1. Clean the text: lowercase, remove sales phrases, fix small typos.
2. Read details: model, colour, RAM, storage, size, capacity, wattage, condition and pack.
3. Group listings only when brand and all important details are the same.
4. If a detail is missing, do not guess. Keep the listing alone for review.

## Assumptions
- A different colour, size, storage, condition (new or renewed) or pack size is a different product.
- Midnight Black and Matte Black = Black, Ocean Blue = Blue, Sky Blue = Light Blue,
  Mint Green = Green. Groups that rely on this are marked medium.
- The brand column is correct. Price is not used for matching.

## Limitations
The model list and rules are written for this catalogue. New product types need new rules.

## Design note: 20 million listings, 100,000 new every day
- Parse each listing once and save its product key in an indexed database, so a new listing is a
  quick lookup instead of a comparison with every listing.
- Process the first 20 million in parallel, split by category and brand.
- Replace the hand-written model list with a product catalogue and a trained attribute extractor.
- For listings the rules cannot read, find similar candidates with embeddings, then let a
  classifier or a person decide. Conflicting details always block a match.
- Check a sample of groups every week to measure precision and recall.
- Store why each listing joined a group, so a wrong rule can be fixed and run again.
