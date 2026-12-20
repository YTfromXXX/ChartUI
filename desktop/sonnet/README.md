# desktop/sonnet — the browser

Static pages, no build step. Open `index.html`.

- `sigma2.js` makes and checks Ed25519 signatures (same results as `ppc_sdk/sigma2.py`).
- `candy.js` handles BIP-only entry and the Candy Flash lane (synthetic while the key is a placeholder).
- `quiz.js` + `quiz.data.js` run the car-navigation quiz; answers match the Python bank.
- `map.js` draws the car-navigation map.
- `searchbay.js` places the search devices on that map page: Mapbox and PurpleAir URL builders (preview only, no requests), the four notation pairs, and two reserved empty bays (shopping, sports and travel).
- `*.data.js` files are generated from `ppc_sdk`; regenerate them with the CLI instead of editing by hand.
