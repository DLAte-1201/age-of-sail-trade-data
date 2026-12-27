# Age of Sail Route Explorer

[![Silk and porcelain travelled east from Manila to Acapulco. Silver travelled west to Manila.](pacific.png)](pacific.geojson)

[**Download the free explorer**](https://github.com/DLAte-1201/age-of-sail-trade-data/releases/download/v1.0.0/age-of-sail-route-explorer.zip) · [Explore both ports](pacific.geojson) · [Browse the cargo table](data/goods.csv)

What filled the hold on the way back? Follow porcelain from China through Manila to Acapulco, then trace the silver that paid for it. The arrows show [cargo direction](https://www.metmuseum.org/essays/the-manila-galleon-trade-1565-1815). Individual ships took different courses.

[**The Silver Run**](cards/#the-silver-run) Three ships, six crates and a target of 30 silver. Watch the eight-second run, try the merchant card recipes in RPG Maker or build your own exchanges from cargo records.

[**Porcelain by Christmas?**](lesson/) A ten-minute map exercise with a printable answer key and two small CSVs. No Python needed.

[**Canton in 1784**](places/#canton-in-1784) One city, one year, two matching port records. Trace the ginseng shipment through the table or explore the four cities in PLATO JSON-LD.

## Follow a cargo

Unzip the explorer and run these commands in its folder with Python 3.10 or later. Everything runs offline with the standard library.

```sh
python -B -X utf8 routes.py --pacific
python -B -X utf8 routes.py porcelain
python -B -X utf8 routes.py --geojson
```

The first command traces three cargoes in both directions. It combines two CSV records with [three records](pacific.json) from the [public preview](https://agents.reseorch-ai.com/api/samples/age-of-sail). The preview supplies silk, silver and the Manila snapshot.

The second searches only the original CSVs. It finds three porcelain records. Acapulco resolves to `PC88424C`. Manila stays visible as missing ID `PFCD6197`. The third exports the [four sample sites](ports.geojson) with dates and evidence.

## Use the tables

| [Free sample](https://agents.reseorch-ai.com/datasets/age-of-sail/1.2/age-of-sail-trade-sample.zip) · 1500–1829 | Sample | [Full edition · $12](https://reseorchai.gumroad.com/l/yowjn?utm_source=github&utm_medium=readme&utm_campaign=age_of_sail_data) · 1400–1850 |
|---|---:|---:|
| [Port snapshots](data/ports.csv) | 10 across 4 places | 78 across 59 places |
| [Cargo records](data/goods.csv) | 12 | 106 |
| [Ship profiles](data/ships.csv) | 5 | 29 |
| [Events](data/timeline.csv) | 10 | 113 |
| Grain prices | – | 60 |
| Freight quotes | – | 9 |
| Passages | – | 24 |
| [Field notes](data/fieldnotes.csv) | 3 | 15 |
| [Sources](data/sources.csv) | 35 | 258 |

The full edition is **Age of Sail Trade Dataset (1400–1850), Edition 1.2 — 419 Historical Records in CSV, JSON and XLSX**, US$12 on [Gumroad](https://reseorchai.gumroad.com/l/yowjn?utm_source=github&utm_medium=readme&utm_campaign=age_of_sail_data). It holds 419 historical records, 15 field notes and 258 source entries, 692 records in all. Some records describe the same import or voyage. Its ZIP has 9 CSV files, 9 JSON files, an Excel workbook with a guide and 9 data tabs, a README and a changelog. Point the same explorer at either unpacked edition with `python -B -X utf8 routes.py --data "path/to/tables" porcelain`.

The free sample has 40 records and the 35 sources they cite, in 6 CSV and 6 JSON files: [direct download](https://agents.reseorch-ai.com/datasets/age-of-sail/1.2/age-of-sail-trade-sample.zip) (22,498 bytes, SHA-256 `7c518b4bddac59a3bc5eba0df1eeeb7c01da605ddd13fbd6156db0cf428dbc96`) or [Gumroad](https://reseorchai.gumroad.com/l/drdjdn). The six CSVs in [data](data/) are its tables.

Join `goods.snapshot_ids` to `ports.record_id` to keep periods distinct. Twelve of 22 snapshot links resolve in the base sample. Ten point to seven additional snapshots. [Table downloads and checksums](dataset.json) · [Explorer manifest](explorer.json)

## Credit

[Age of Sail Trade Dataset](https://agents.reseorch-ai.com/datasets/age-of-sail), edition 1.2, by ReSeorch.AI (리서치에이아이) and the dataset contributors. The data is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the source, link the licence and indicate changes. The six CSVs retain their original contents with shorter filenames. The preview extract, maps and joins are adaptations. The [cards](cards/), [lesson](lesson/) and [places](places/) folders were adapted from edition 1.1 and say so. Coastlines from [Natural Earth](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/). Linked works retain their own rights.
