"""Kleinanzeigen price check: what does a used item really cost in Germany?

Runs the rel8ble/kleinanzeigen-scraper actor on Apify (or reads a saved JSON
file), writes every ad to kleinanzeigen_ads.csv and prints, per search:
  - asking-price spread (low / 25% / median / 75% / high) for priced ads
  - how many ads are VB-only, free, private vs commercial, shipping vs pick-up
  - possible bargains: priced ads far below the median of the same search
  - places with the most ads

Examples:
  python example.py "fahrrad"
  python example.py "dyson v11" "iphone 13" --locations Berlin --radius 30
  python example.py "e-bike" --price-min 300 --price-max 2500 --seller private
  python example.py --from-json sample.json        # offline, no token needed
"""

import argparse
import csv
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

ACTOR_ID = "rel8ble/kleinanzeigen-scraper"
CSV_FIELDS = [
    "searchQuery", "position", "title", "price", "priceText", "priceType",
    "postalCode", "city", "postedAt", "categoryName", "sellerType", "shopName",
    "shippingAvailable", "buyNowEnabled", "isTopAd", "url",
]


def run_actor(args):
    from apify_client import ApifyClient  # pip install apify-client

    token = os.environ.get("APIFY_TOKEN", "<YOUR_APIFY_TOKEN>")
    if token.startswith("<"):
        sys.exit("Set APIFY_TOKEN (Apify console > Settings > API & Integrations).")
    run_input = {
        "searchQueries": args.queries,
        "maxItems": args.max_items,
        "sellerType": args.seller,
        "sort": "newest",
    }
    if args.locations:
        run_input["locations"] = args.locations
        run_input["radiusKm"] = args.radius
    if args.categories:
        run_input["categories"] = args.categories
    if args.price_min is not None:
        run_input["priceMin"] = args.price_min
    if args.price_max is not None:
        run_input["priceMax"] = args.price_max

    client = ApifyClient(token)
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    return list(client.dataset(run["defaultDatasetId"]).iterate_items())


def pct(sorted_vals, q):
    """Simple nearest-rank percentile on an already sorted list."""
    if not sorted_vals:
        return None
    i = min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))
    return sorted_vals[i]


def euro(v):
    return "-" if v is None else f"{v:,.0f} EUR".replace(",", ".")


def report(ads, bargain_share):
    by_query = defaultdict(list)
    for ad in ads:
        by_query[ad.get("searchQuery") or "(url)"].append(ad)

    for query, rows in by_query.items():
        offers = [r for r in rows if r.get("adType", "offer") == "offer"]
        priced = sorted(r["price"] for r in offers if isinstance(r.get("price"), (int, float)) and r["price"] > 0)
        vb_only = sum(1 for r in offers if r.get("price") is None and r.get("priceType") == "negotiable")
        free = sum(1 for r in offers if r.get("priceType") == "free" or r.get("categoryName") == "Verschenken")
        sellers = Counter(r.get("sellerType") or "unknown" for r in offers)
        ships = sum(1 for r in offers if r.get("shippingAvailable"))

        print(f"\n== {query}: {len(offers)} offers ==")
        if priced:
            print(f"asking price  low {euro(priced[0])} | 25% {euro(pct(priced, .25))} | "
                  f"median {euro(statistics.median(priced))} | 75% {euro(pct(priced, .75))} | high {euro(priced[-1])}"
                  f"  ({len(priced)} priced ads)")
        print(f"VB only {vb_only} | free {free} | private {sellers.get('private', 0)} | "
              f"commercial {sellers.get('commercial', 0)} | ships {ships} | pick-up only {len(offers) - ships}")

        if priced:
            median = statistics.median(priced)
            cheap = sorted(
                (r for r in offers if isinstance(r.get("price"), (int, float))
                 and 0 < r["price"] <= median * bargain_share),
                key=lambda r: r["price"],
            )
            print(f"\nPriced at or under {bargain_share:.0%} of the median ({euro(median * bargain_share)}):")
            for r in cheap[:10]:
                where = f"{r.get('postalCode') or ''} {r.get('city') or ''}".strip()
                print(f"  {euro(r['price']):>10}  {r['title'][:55]:<55}  {where}")

        places = Counter(r.get("city") for r in offers if r.get("city"))
        top = ", ".join(f"{c} ({n})" for c, n in places.most_common(5))
        print(f"\nMost ads: {top}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("queries", nargs="*", default=["fahrrad"], help="search keywords")
    p.add_argument("--locations", nargs="*", help="cities, districts or 5-digit postcodes")
    p.add_argument("--radius", type=int, default=30, help="km around each place (default 30)")
    p.add_argument("--categories", nargs="*", help='category ids or German names, e.g. 217 "Elektronik"')
    p.add_argument("--price-min", type=int)
    p.add_argument("--price-max", type=int)
    p.add_argument("--seller", choices=["any", "private", "commercial"], default="any")
    p.add_argument("--max-items", type=int, default=200, help="ads per search (default 200)")
    p.add_argument("--bargain", type=float, default=0.5, help="flag ads at or under this share of the median (default 0.5)")
    p.add_argument("--from-json", help="read ads from a saved dataset JSON instead of calling Apify")
    p.add_argument("--out", default="kleinanzeigen_ads.csv")
    args = p.parse_args()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            ads = json.load(f)
    else:
        ads = run_actor(args)

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(ads)
    print(f"Saved {len(ads)} ads to {args.out}")
    report(ads, args.bargain)


if __name__ == "__main__":
    main()
