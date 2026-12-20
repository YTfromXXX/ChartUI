# desktop/sonnet — the browser

Static pages, no build step. Open `index.html`.

- `sigma2.js` makes and checks Ed25519 signatures (same results as `ppc_sdk/sigma2.py`).
- `candy.js` handles BIP-only entry and the Candy Flash lane (synthetic while the key is a placeholder).
- `quiz.js` + `quiz.data.js` run the car-navigation quiz; answers match the Python bank.
- `map.js` draws the car-navigation map.
- `searchbay.js` places the search devices on that map page: Mapbox and PurpleAir URL builders (preview only, no requests), the four notation pairs, and two reserved empty bays (shopping, sports and travel).
- `mapsearch.js` is the map's search device: a 12-place gazetteer (approximate coordinates), a query parser ("東京駅から愛知県上空"), great-circle routes, a flat Web Mercator view and a spin-orbit view whose radius is a PM2.5 mass concentration. The concentration is a seeded SYNTHETIC curve, not a measurement.
- `netsearch.js` is the net-search layer (`sonnet://search/`; text typed in the address bar that is not a URL goes there). It routes to the map search or an offline index of the browser's own pages; the shopping and sports-travel bays are reserved, and the MENTE and ChartUI search devices are registered but OFF until started in order. It makes no network request.
- `*.data.js` files are generated from `ppc_sdk`; regenerate them with the CLI instead of editing by hand.
