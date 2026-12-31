# Ten small contributions

Run `python3 -B -X utf8 -m unittest` from the repository root. Use a small fixture for new data so the published sample stays intact.

1. Show which cargoes appear in a search with `--list-goods`. Start in [routes.py](routes.py) and check that porcelain appears once despite its three rows.
2. Add a list of place names a visitor can copy. Start with [the route column](data/goods.csv) and check that Amsterdam and Middelburg appear separately.
3. Add an example for the 1786 cotton order. Start with [the Bombay row](data/goods.csv) and show how an order differs from the 1828 trade record.
4. Make a two-question worksheet about overlapping years. Start in [the Canton exercise](places/README.md) and include the two IDs that cover 1784 in the answer key.
5. Add a CSV output option for filtered cargo rows. Start in [routes.py](routes.py) and round-trip a quoted field with Python’s CSV reader.
6. Compare two possible ship complements. Start with [the ship profiles](data/ships.csv) and explain why the San Agustín headcount includes passengers.
7. Write a second departure-date exercise. Start in [crossings.csv](lesson/crossings.csv) and check the calendar-month arithmetic across a year boundary.
8. Make a second price puzzle with a tie. Start at `variants` in [recipe.py](cards/recipe.py) and confirm that two distinct loads share the highest score.
9. Add a worked example for someone using a spreadsheet. Start with [the join audit](places/join-audit.csv) and show how to count the ten rows marked “outside sample”.
10. Add a test for two cargoes sharing a missing port. Start in [the route fixtures](test_routes.py) and check that GeoJSON keeps both cargo IDs on one unresolved entry.
