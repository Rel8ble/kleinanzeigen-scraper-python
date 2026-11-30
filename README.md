# Kleinanzeigen Scraper in Python: eBay Kleinanzeigen ads and prices as JSON / CSV

Scrape **Kleinanzeigen** (formerly **eBay Kleinanzeigen**), Germany's biggest classifieds site, from Python: search by keyword, category, city or postcode + radius, price range and private or commercial seller, and get every ad back as clean JSON (title, price, VB / fixed / free, postcode, place, date, category, seller type, shop, shipping, photos, URL). This repo shows how to call the [Kleinanzeigen Scraper & API](https://apify.com/rel8ble/kleinanzeigen-scraper) on Apify with the official `apify-client`, plus a small **used-price checker** (`example.py`) that turns a search into a price spread, a bargain list and a CSV.

> Disclosure: I built this actor; it's a paid tool on Apify ($0.20 per 1,000 ads, no start fee). Unofficial: not affiliated with or endorsed by Kleinanzeigen.

## Why use it

- **Price a used item before you buy or sell**: real asking prices for a model across Germany or within 30 km of your city.
- **Resale and flipping**: a scheduled `newest` search with a price ceiling catches underpriced ads early.
- **Dealer and competitor monitoring**: commercial sellers come with their shop name and shop page.
- **Market research**: supply and asking prices by category, city and state.
- No headless browser, no login: it reads the public result pages over plain HTTP, 25 ads per request.

## Quick start (Python)

```bash
pip install apify-client
```

```python
from apify_client import ApifyClient

client = ApifyClient("<YOUR_APIFY_TOKEN>")

run = client.actor("rel8ble/kleinanzeigen-scraper").call(run_input={
    "searchQueries": ["e-bike"],
    "locations": ["München"],
    "radiusKm": 30,
    "priceMin": 300,
    "priceMax": 2500,
    "sellerType": "private",
    "maxItems": 100,
})

for ad in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(ad["priceText"], ad["title"], ad["postalCode"], ad["city"])
```

Get your token in the Apify console under Settings > API & Integrations.

## Quick start (Node.js)

```js
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: '<YOUR_APIFY_TOKEN>' });
const run = await client.actor('rel8ble/kleinanzeigen-scraper').call({
    searchQueries: ['dyson v11'],
    sellerType: 'any',
    maxItems: 200,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(items.length, 'ads', items[0]);
```

## The used-price checker (`example.py`)

```bash
pip install -r requirements.txt
export APIFY_TOKEN=<YOUR_APIFY_TOKEN>        # PowerShell: $env:APIFY_TOKEN="..."

python example.py "fahrrad"
python example.py "dyson v11" "iphone 13" --locations Berlin --radius 30
python example.py "e-bike" --categories 217 --price-min 300 --price-max 2500 --seller private
python example.py --from-json sample.json   # offline, no token, uses the real sample below
```

It writes `kleinanzeigen_ads.csv` and prints, per search: the asking-price spread (low / 25% / median / 75% / high), how many ads are VB-only, free, private, commercial, shipped or pick-up only, the ads priced at or under half the median (`--bargain 0.5`), and the places with the most ads.

Real output on `sample.json` (the 20 newest ads for `fahrrad`, all of Germany, prefilled cloud run of 28 Oct 2026):

```
Saved 20 ads to kleinanzeigen_ads.csv

== fahrrad: 20 offers ==
asking price  low 6 EUR | 25% 20 EUR | median 200 EUR | 75% 1.200 EUR | high 2.500 EUR  (17 priced ads)
VB only 2 | free 1 | private 19 | commercial 1 | ships 9 | pick-up only 11

Priced at or under 50% of the median (100 EUR):
       6 EUR  ABUS Smiley 3.0 Kinder Fahrradhelm                       21244 Buchholz in der Nordheide
      15 EUR  FELGENSCHUHE FAHRRADTRÄGER  NEU                          37632 Holzen
      15 EUR  Fahrradkindersitz schwarz-grau mit Sicherheitsgurt       31157 Sarstedt
      20 EUR  Fahrrad 28 Zoll MC KENZIE                                71334 Waiblingen
      20 EUR  Puky Kinderfahrrad                                       47139 Meiderich/Beeck
      60 EUR  Puky Kinderfahrrad Prinzessin Lillifee, pink             56564 Neuwied
      80 EUR  Fahrrad  Bulls Damen Fahrrad                             86637 Wertingen
      95 EUR  Wie Neu Wishbone Dreirad Laufrad Roller Kinderfahrrad    52477 Alsdorf
```

What that shows: a broad keyword like `fahrrad` mixes €6 helmets with €2,500 mountain bikes, so the "bargains" are mostly accessories and kids' bikes. For a useful price check, search a model name (`"cube reaction"`, `"giant stance"`), add a category (`--categories 217` = Fahrräder & Zubehör) and a price floor. 2 of the 20 ads were VB with no number, and 11 of 20 were pick-up only, which matters if you are buying from far away.

## Sample output (one row)

Real row from the same run (a commercial seller; private sellers' ads are in `sample.json` without seller ids or links):

```json
{
  "id": "2866016380",
  "url": "https://www.kleinanzeigen.de/s-anzeige/-super-angebote-gebrauchte-rennraeder-gravel-trekking-ab-500-/2866016380-217-6433",
  "title": "✨SUPER-ANGEBOTE Gebrauchte Rennräder Gravel Trekking ab 500€",
  "price": null,
  "priceText": "VB",
  "priceType": "negotiable",
  "currency": "EUR",
  "postalCode": "80686",
  "city": "Laim",
  "postedAt": "2026-10-07",
  "categoryName": "Fahrräder & Zubehör",
  "parentCategoryName": "Auto, Rad & Boot",
  "adType": "offer",
  "sellerType": "commercial",
  "shopName": "Bicycle-REpublic | The land of 2nd hand bikes",
  "shopUrl": "https://www.kleinanzeigen.de/pro/bicycle-republic",
  "shippingAvailable": true,
  "buyNowEnabled": false,
  "imageCount": 5,
  "isTopAd": true,
  "searchQuery": "fahrrad",
  "position": 1
}
```

Full rows also carry `oldPrice`, state, category ids, photo URLs, `hasVideo`, `isHighlighted` and `scrapedAt`. With `includeDetails: true` you also get the full description, attributes (Zustand, Art, Typ, Größe ...), shipping cost and seller badges.

## Input

| Field | Type | Default | What it does |
|---|---|---|---|
| `searchQueries` | array | `["fahrrad"]` | Keywords, as you would type them on the site |
| `categories` | array | - | Category ids or German names, e.g. `217` or `Fahrräder & Zubehör` |
| `locations` | array | - | Cities, districts or 5-digit postcodes |
| `radiusKm` | integer | - | Radius around each place: 5, 10, 20, 30, 50, 100, 150, 200 |
| `priceMin` / `priceMax` | integer | - | Price range in whole euros (VB-only ads drop out of any price filter) |
| `sellerType` | string | `any` | `any`, `private` or `commercial` |
| `adType` | string | `offer` | `offer`, `wanted` (Gesuche) or `any` |
| `buyNowOnly` | boolean | `false` | Only "Direkt kaufen" ads |
| `shipping` | string | `any` | `any`, `yes` (seller ships) or `no` (pick-up only) |
| `sort` | string | `newest` | `newest`, `price_asc` or `price_desc` |
| `startUrls` | array | - | Result or ad URLs copied from kleinanzeigen.de |
| `maxItems` | integer | `100` | Ads per search; `0` = all |
| `deepSearch` | boolean | `true` | Splits searches bigger than the site's 1,250-ad cap |
| `includeDetails` | boolean | `false` | Opens each ad for description and attributes |

## Price

**$0.20 per 1,000 ads**, pay per result, details included, no start fee; Apify platform usage and proxies are included. A 20-ad check costs $0.004; 10,000 ads cost $2.00. New Apify accounts get monthly free credit.

## Limits

- Kleinanzeigen shows at most 1,250 ads per search; deep search splits bigger searches by state, sub-category and price band. Ads with no price ("VB" only) can't be reached by a price band, so a search that needs price splitting can miss a few percent of them.
- Requests are paced to stay polite (about 50-150 pages a minute), so a search for every bike in Germany takes hours. Narrow by category and place.
- Recent ads have exact Berlin-time timestamps; older ones only a date.
- Pinned "TOP" ads appear at the top of each page; `isTopAd` marks them.
- Not included: seller names, phone numbers, e-mails, chat messages, view counts, sold-ad history, anything behind a login.

## Links

- Actor on the Apify Store: https://apify.com/rel8ble/kleinanzeigen-scraper
- Tutorial on dev.to: https://dev.to/rel8ble/getting-kleinanzeigende-ads-and-prices-as-json-with-python-no-login-no-browser-jii
- Related repos: [vinted-scraper-python](https://github.com/Rel8ble/vinted-scraper-python), [ebay-scraper-python](https://github.com/Rel8ble/ebay-scraper-python)

## License

MIT, see [LICENSE](LICENSE).

Need a custom scraper or a ready dataset? Hire me on Fiverr: https://www.fiverr.com/rel8ble
