# SportyBella — Design Preview

Conversion-focused redesign preview for [sportybella.com](https://sportybella.com), built by [Palmetto AI Automation](https://palmettoaiautomation.com).

**This is a static demo, not the live store.** All products, prices, images and reviews shown are real data from the live store; checkout is disabled. The final build ships as a Shopify Online Store 2.0 theme (Dawn 15 base) on the client's existing store — no migration, no downtime.

## Structure

- `index.html` — homepage
- `collections/*.html` — sport / type / sale / personalized / gifts collections
- `products/*.html` — product pages
- `data/*.json` — real store data harvested from the live storefront APIs
- `build.py` — static site generator (`python3 build.py` regenerates all pages)

Demo pages are `noindex` — this preview must never compete with the live store in search.
