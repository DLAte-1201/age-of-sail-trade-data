"""Print a merchant-card design and verify the best load. Python 3.10+, standard library."""
import argparse
import csv
import itertools
import json
from pathlib import Path

def variants(data):
    rules = data["fictional"]
    silk, porcelain = (rules["stock"][k] for k in ("Silk", "Porcelain"))
    holds = rules["hold_size"]
    prices = rules["voyage_prices"]
    if silk + porcelain != holds * len(prices):
        raise ValueError("The stock must fill the holds exactly.")
    for amounts in itertools.product(range(holds+1), repeat=len(prices)):
        if sum(amounts) != silk:
            continue
        loads = ["S"*n + "P"*(holds-n) for n in amounts]
        payouts = [p["Silk"]*n + p["Porcelain"]*(holds-n) for n,p in zip(amounts,prices)]
        yield sum(payouts), loads, payouts

def notes(base, names=("Silk", "Porcelain", "Silver")):
    receipt = base + len(names) - 1
    for offset, name in enumerate(names):
        action = "Draw 1" if offset+base==receipt else f"Add {receipt} to hand"
        yield (f"Skill {base+offset}  {name}\n"
               f"<Card Actions>\n{action}\nRemove this\n</Card Actions>")

def cargo_rows(data, table):
    if table is None:
        history = data["historical"]
        for item in history["cargo"]:
            yield (item["record_id"],item["name"],tuple(item["port_snapshot_ids"]),
                   *history["years_in_records"]," → ".join(item["segment"]),item["evidence"])
        return
    seen=set()
    with table.open(encoding="utf-8-sig",newline="") as fp:
        reader = csv.DictReader(fp)
        required = {"good","record_id","snapshot_ids","year_from","year_to","route","source_url"}
        if not required <= set(reader.fieldnames or []):
            raise ValueError("Select a goods CSV with the dataset's original headers.")
        for row in reader:
            if not all((row[name] or "").strip() for name in required):
                raise ValueError(f"Missing cargo, route, source or identifiers in row {reader.line_num}.")
            key = row["record_id"]
            years = int(row["year_from"]),int(row["year_to"])
            if not key or key in seen or years[1]<years[0] or not row["good"].strip():
                raise ValueError(f"Check record ID, cargo or years in row {reader.line_num}.")
            seen.add(key)
            yield (key,row["good"],tuple(row["snapshot_ids"].split()),*years,row["route"],row["source_url"])

def matches(rows):
    for a,b in itertools.combinations(rows,2):
        if len(a[2])!=2 or a[2][0]==a[2][1] or a[2]!=b[2][::-1] or a[1]==b[1]:
            continue
        start,end=max(a[3],b[3]),min(a[4],b[4])
        if start<=end:
            yield a,b,start,end

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first-id",type=int,help="First of the unused skill IDs")
    parser.add_argument("--notes",action="store_true",help="Print only the skill note examples")
    parser.add_argument("--goods",type=Path,help="Select an unpacked goods CSV instead of the three-card extract")
    parser.add_argument("--pairs",action="store_true",help="Show candidate reciprocal cargoes, dates and sources")
    parser.add_argument("--pair",nargs=2,metavar=("OUT","BACK"),help="Make a two-skill exchange from matching record IDs")
    args = parser.parse_args()
    data = json.loads(Path(__file__).with_name("cargo.json").read_text(encoding="utf-8"))
    rules = data["fictional"]
    base = rules["skill_example"]["base_id"] if args.first_id is None else args.first_id
    if base<1:
        parser.error("Choose positive, unused skill IDs in your own project.")
    if args.pairs and (args.notes or args.pair):
        parser.error("List pairs or generate notes in one run.")
    if args.goods and not (args.pairs or args.pair):
        parser.error("Use --pairs or --pair OUT BACK with --goods.")
    if args.pairs or args.pair:
        try:
            pairs=list(matches(cargo_rows(data,args.goods)))
        except (ValueError, TypeError, AttributeError, csv.Error, OSError) as e:
            parser.error(str(e))
        if args.pairs:
            print(f"{len(pairs)} candidate exchanges. Check the source routes before reuse.")
            for a,b,start,end in pairs:
                print(f"{start}–{end}   {a[0]} + {b[0]}")
                for item in (a,b):
                    print(f"  {item[1]}   {item[5]}   {item[6]}")
            return
        for a,b,_,_ in pairs:
            if {a[0],b[0]}==set(args.pair):
                selected={a[0]:a[1],b[0]:b[1]}
                print("\n\n".join(notes(base,[selected[k] for k in args.pair])))
                return
        parser.error("No matching pair. Check --pairs for this table.")
    if args.notes:
        print("\n\n".join(notes(base)))
        return
    print("S = Silk, P = Porcelain. All prices and quantities are fictional.")
    plans = sorted(variants(data),reverse=True)
    for total,loads,payouts in plans:
        print("  ".join(loads), "  ", " + ".join(map(str,payouts)), "=", total, rules["currency"])
    print("Maximum", plans[0][0], " / Target", rules["target"])

if __name__ == "__main__":
    main()
