# The Silver Run

[![Three voyages carry porcelain and silk from Manila to Acapulco. The silver that comes back adds up to 30. Eight-second silent demonstration.](voyages.gif)](cargo.json)

**Three crates of silk. Three crates of porcelain. Two slots per ship.** Can you bring back 30 silver in three trips?

[Download the free recipe ZIP](https://raw.githubusercontent.com/DLAte-1201/age-of-sail-trade-data/main/cards/silver-run.zip) · [Copy the skill notes](#try-it-in-rpg-maker) · [Check your hand](#check-your-hand)

## Try it in RPG Maker

Play a cargo card to put a Silver receipt in your hand. Spend the receipt to draw a new card. The receipt stands for a sale. You decide how much the sale is worth.

This small example uses [Card Game Combat's documented Core Engine actions](https://card-game-combat-help.alwaysdata.net/doku.php?id=plugin-core). It assumes you already have a working card battle in RPG Maker MV or MZ. We made the animation above in a separate browser prototype. We have not tested these notes inside the plugin.

1. Pick three unused skill IDs. This example uses **201** for Silk, **202** for Porcelain and **203** for Silver. If your Silver ID differs, replace 203 below.
2. Start with a self-targeting skill that works in your deck. Copy its targeting and cost settings into the new skills. Use the following blocks in their Note fields.
3. Put the two goods in a test hand with space for a receipt and at least one card left in the deck. Leave Silver out of the starting deck.

**Silk and Porcelain** each use this block.

```text
<Card Actions>
Add 203 to hand
Remove this
</Card Actions>
```

**Silver** uses this block.

```text
<Card Actions>
Draw 1
Remove this
</Card Actions>
```

Play Silk. You should get one Silver and the played Silk should leave play. Spend Silver and check that you draw one card. Repeat with Porcelain. The notes handle the exchange only. The three voyages, prices and score belong to the separate puzzle.

## Check your hand

| Voyage | Silver per silk | Silver per porcelain |
|---|---:|---:|
| I | 2 | 6 |
| II | 5 | 2 |
| III | 4 | 4 |

<details>
<summary>Show the winning cargo</summary>

Pack two porcelain on I for 12, two silk on II for 10, then one of each on III for 8. A mixed hold on every crossing earns only 23. The third buyer pays the same for both goods, so save the leftovers for that crossing.

</details>

Unzip the [free recipes](https://raw.githubusercontent.com/DLAte-1201/age-of-sail-trade-data/main/cards/silver-run.zip). The skill notes are plain text. To change IDs or find exchanges, keep [recipe.py](recipe.py) and [cargo.json](cargo.json) together. Run these commands from that folder with Python 3.10 or later. They work offline with no extra packages and leave your project untouched.

```sh
python -X utf8 recipe.py
python -X utf8 recipe.py --notes --first-id 301
python -X utf8 recipe.py --pairs
python -X utf8 recipe.py --pair G3A656BA GBC1179D --first-id 47
```

The first command checks all seven cargo allocations. The second prints three skill templates using IDs 301–303. The last two list possible exchanges and turn a porcelain shipment and its silver return into a two-card version.

## Build another trade

The [free three-card extract](cargo.json) gives you two exchanges on the same crossing. We also tried the tool on our [full 102-row cargo table, US$12](https://reseorchai.gumroad.com/l/yowjn?utm_source=github&utm_medium=example&utm_campaign=merchant_cards). It found **nine candidate exchanges across three port pairs**. If you already have edition 1.1, point it at the unpacked goods file.

```sh
python -X utf8 recipe.py --goods "age-of-sail-trade-1400-1850-goods.csv" --pairs
```

Two records qualify when they describe different goods, name exactly two distinct port snapshots in reverse order and share at least one calendar year. The list gives you leads for a design. Check the route wording and sources before treating two cargoes as parts of one historical voyage. The smaller [12-row CSV](../data/goods.csv) alone yields zero pairs. We joined it with two rows from the [free Pacific preview](../pacific.json) for this example.

## Sources and credit

The [Met's account of the Manila galleon trade](https://www.metmuseum.org/essays/the-manila-galleon-trade-1565-1815) describes the exchange of Asian goods for American silver. These three records cover 1571–1815. Quantities, prices, skills and scoring are invented.

Data credit for reuse — Adapted from the [Age of Sail Trade Dataset 1.1](https://agents.reseorch-ai.com/datasets/age-of-sail) by ReSeorch.AI and the dataset contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We shortened the routes to one Pacific crossing and added fictional game values. Linked works retain their own rights.

ReSeorch.AI sells the full dataset. We used AI assistance for the prototype, illustrations, recipe and tests. This independent example includes no third-party plugin or artwork. No endorsement is implied.
