# Canton in 1784

[![One date intersects two of five Canton records. The 1750–1799 period and the 1784–1785 Empress of China voyage both cover 1784.](canton.svg)](join-audit.csv)

**Which record belongs to the ginseng shipment from New York?** The cargo row names the *Empress of China* outward voyage. Both date ranges fit. Only the second record carries the ID the compiler assigned to this shipment.

| What the table records | Years | ID |
|---|---|---|
| Canton trade across the late 18th century | 1750–1799 | `PDD96D37` |
| *Empress of China* round trip | 1784–1785 | **`PF561461`** |

The voyage left New York in February 1784 and returned in May 1785. Its bar covers the two calendar years it touched. [Read Columbia’s account](https://afe.easia.columbia.edu/special/china_1750_us.htm) · [Find the cargo](../data/goods.csv) · [See all five Canton records](../data/ports.csv)

## Try the join

Open the [comparison table](join-audit.csv) and find `GBE3577B`. The Canton row keeps the voyage-specific port record. The New York row keeps `P21CF543` even though that snapshot lies outside the free tables. Dropping that row would erase the departure from this example.

We paired the city IDs and snapshot IDs in their original order. We then compared the explicit IDs with a rule that chooses **every** record for the same city covering the cargo's entire date range. End years count. Across the free sample, the rule produces 19 candidates for 12 resolved references. Seven candidates belong to a different record than the one the cargo cites.

The counts measure links in the tables. Several cargoes can share a ship, and the dates describe record coverage. They cannot tell us annual volume or the number of voyages.

## Download the linked data

- [Four cities in PLATO JSON-LD](ports.jsonld) · Ten dated records and four undated city locations. Each record retains the source references for its own scope.
- [All 22 cargo-to-port references as CSV](join-audit.csv) · Ten unresolved references point to seven distinct IDs outside the sample.
- [Map the modern city points](../ports.geojson) · [File sizes, checksums and field notes](manifest.json)

Canton and Batavia appear under their modern city names, Guangzhou and Jakarta. The record properties keep the historical labels. Wikidata links are approximate matches to modern cities. The points do not locate individual wharves. The dates do not establish when a name was in use.

The JSON follows the [place-centric profile](https://plato.pelagios.org/guide/json.html) of the experimental [Place Attestation Ontology](https://doi.org/10.5281/zenodo.21688313). It pins the [v0.8.0 context and schemas](https://github.com/pelagios/place-attestation-ontology/tree/v0.8.0/schemas). A dated attestation represents one compiled port record. The `record_id` property connects it to the cargo table. Source titles are short labels from the sample. Follow the original links to check what each source supports.

## Check another table

Run [check_joins.py](check_joins.py) with Python 3.10 or later from the repository root. It reads local CSVs and makes no network requests. Use the folder containing the two tables for an unpacked edition.

```sh
python3 places/check_joins.py
python3 places/check_joins.py --csv
python3 places/check_joins.py --data data
```

On Windows replace `python3` with `py -3`. Replace `data` with the inner folder holding your CSVs to check a different edition. The command writes `status` as `linked` or `unresolved`. The published [audit](join-audit.csv) calls it `sample_status`, displays missing records as `outside sample` and adds an attestation link.

| Edition 1.1 | Cargo records | Port records | Links found by ID | Extra date matches |
|---|---:|---:|---:|---:|
| [Free tables](../data/) | 12 | 10 | 12 of 22 | 7 |
| [Full edition on Gumroad · US$12](https://reseorchai.gumroad.com/l/yowjn?utm_source=github&utm_medium=example&utm_campaign=canton_1784) | 102 | 74 | 137 of 137 | 11 |

These counts are from edition 1.1. The bundled edition 1.2 sample produces the same free counts. Source links in the PLATO example now use the 1.2 catalog. The original row identifiers in the example still refer to edition 1.1.

## Credit

Adapted by ReSeorch.AI from [Age of Sail Trade Dataset, edition 1.1](https://agents.reseorch-ai.com/datasets/age-of-sail), by ReSeorch.AI and the dataset contributors. The data, figure and exercise are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We grouped the public port records by city, added modern city matches, compared two ways to link cargoes and drew the timeline. AI tools assisted with the work. Links to other publications do not change their licences.
