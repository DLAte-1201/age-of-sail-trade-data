# Age of Sail Route Explorer

What went from New York to Canton in 1784? Search a small set of historical trade records by direction and year. Teachers can compare a voyage with its return trip. Game makers can turn a cargo exchange into a card puzzle.

Use **Code → Download ZIP** on this page and unzip it, or clone the repository. Open a terminal in the folder containing `routes.py`. Use Python 3.10 or later. The examples use only the standard library and run offline. On Windows, replace `python3` with `py -3`.

```sh
python3 -X utf8 routes.py --from "New York" --to Canton --year 1784
```

You should see **animal skins** (`GF47118C`) and **ginseng** (`GBE3577B`). Both rows cite [Columbia’s account of the voyage](https://afe.easia.columbia.edu/special/china_1750_us.htm). They describe one outward trip. The message about `P21CF543` means the sample lacks the New York port record. The route still names the city.

[Browse the cargo rows](data/goods.csv) · [Find a source](data/sources.csv) · [See the two Pacific ports](pacific.geojson)

## Five minutes with a class

Ask what came back on the *Empress of China*. Reverse the places and move forward one year.

```sh
python3 -X utf8 routes.py --from Canton --to "New York" --year 1785
```

Look for **porcelain** (`GEE40045`). Open [the New York report, PDF page 35](https://s-media.nyc.gov/agencies/lpc/arch_reports/123.pdf#page=35) and find the number of boxes in the last paragraph. The report gives 962. Compare the [outward and return rows](data/goods.csv). Both use Canton record `PF561461`. [Two Canton records cover 1784](places/), so a date alone is ambiguous.

For a paper exercise, [Porcelain by Christmas?](lesson/) includes a printable map, crossing estimates and a teaching key. Allow ten minutes.

## Five minutes with a game prototype

Pack three crates of silk and three of porcelain into three two-slot ships. Write down a load for each voyage using [the prices](cards/#check-your-hand), then compare all seven choices.

```sh
python3 -X utf8 cards/recipe.py
```

Two porcelain, two silk, then one of each (`PP  SS  SP`) earn 12 + 10 + 8 = **30 silver**. A mixed hold every time earns 23. All prices, quantities and scores are fictional.

Turn the porcelain and silver records into two example skill notes.

```sh
python3 -X utf8 cards/recipe.py --pair G3A656BA GBC1179D --first-id 47
```

Skill 47 adds Silver (48) to the hand. Skill 48 draws one card. The command prints text. [The Silver Run](cards/) explains the rules and what remains untested in RPG Maker.

## What the records can tell you

Use place names from the `route` column, in order. Capitalization and repeated spaces do not matter. Quote names with spaces. A match can pass through other stops. In “Amsterdam and Middelburg” either name matches the destination. The first and last years both count.

A **Voyage** row describes a trip. A **Trade** row may cover a long period without establishing a sailing in any particular year. An **Order** records a plan. An empty result means the selected records give no answer. They cannot establish annual volumes or the absence of trade.

The [six CSVs](data/) contain 12 cargo rows, 10 dated records for four ports, five ship profiles, ten events, three field notes and 35 sources. A port can have several records. Match `goods.snapshot_ids` to `ports.record_id` in the same order as `goods.port_ids`. Twelve of 22 links resolve. The other ten refer to seven IDs outside the sample.

`python3 -X utf8 routes.py porcelain` searches the CSVs. Add `--geojson` to write port points and unresolved IDs to standard output. The [static map](ports.geojson) is a shorter view.

`python3 -X utf8 routes.py --pacific` selects a separate three-cargo example. It combines the sample’s porcelain and Acapulco rows with silk, silver and Manila from [the preview](pacific.json). Use `--pacific --from Acapulco --to Manila --year 1700` to find silver. The arrows show trade direction.

[![Porcelain and silk went east from Manila to Acapulco. Silver went west.](pacific.png)](pacific.geojson)

For another edition, pass `--data` the directory containing the goods, ports and sources CSVs. The [free data ZIP](https://agents.reseorch-ai.com/datasets/age-of-sail/1.2/age-of-sail-trade-sample.zip) contains tables. After extraction use its inner `age-of-sail-trade-sample/` folder. This repository already includes the sample. [Downloads and checksums](dataset.json) · [Explorer files](explorer.json) · [Full edition on Gumroad](https://reseorchai.gumroad.com/l/yowjn?utm_source=github&utm_medium=readme&utm_campaign=age_of_sail_data)

## Free sample and full edition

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

The full edition is **Age of Sail Trade Dataset (1400–1850), Edition 1.2 — 419 Historical Records in CSV, JSON and XLSX**, US$12 on [Gumroad](https://reseorchai.gumroad.com/l/yowjn?utm_source=github&utm_medium=readme&utm_campaign=age_of_sail_data). It holds 419 historical records, 15 field notes and 258 source entries, 692 records in all. Some records describe the same import or voyage. Its ZIP has 9 CSV files, 9 JSON files, an Excel workbook with a guide and 9 data tabs, a README and a changelog.

## Check the work

Run `python3 -B -X utf8 -m unittest` for offline checks. Run `python3 -B -X utf8 -m unittest tests.live_sources` separately to open the citations. The network check reports each primary response and tests [listed alternatives](source_access.json). Three are archives. The Spanish Navy page is a separate account of the 1565 crossing. An accessible page alone does not verify a historical claim.

[Ten small contributions](ISSUES.md) include starting files and a way to check each change.

## Credit

[Age of Sail Trade Dataset](https://agents.reseorch-ai.com/datasets/age-of-sail), edition 1.2, by ReSeorch.AI (리서치에이아이) and the dataset contributors. The data is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Give credit, link the licence and indicate changes. The six CSVs keep their original contents under shorter names.

The preview, maps and joins are adaptations. The preview, [cards](cards/), [lesson](lesson/) and [places](places/) draw on edition 1.1. Map and place citations use the 1.2 catalog. The preview pairs Manila’s extra source ID with its coordinate URL. Coastlines come from [Natural Earth](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/). Linked works retain their own rights.
