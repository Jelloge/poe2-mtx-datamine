# poe2-mtx-datamine

Checks which PoE 1 weapon skins and pets are in the PoE 2 game files.

## Results

- Weapon skins: 366 of 376 are in PoE 2 (22 of those are missing some weapon types)
- Pets: 507 of 517 are in PoE 2

Full list: [RESULTS.md](RESULTS.md) or [results.csv](results.csv) (searchable on GitHub). There's also a searchable page in `docs/index.html`.

## Run it

Needs Node.js, Python and PoE 2 installed through Steam.

```
npm install
npm run extract:poe2
npm run extract:poe1
npm run compare
npm run build
```

Uses [pathofexile-dat](https://github.com/SnosMe/poe-dat-viewer). Not affiliated with Grinding Gear Games.
