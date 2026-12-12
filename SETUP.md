# Hal.pk: setup (free)

## Go live (GitHub Pages)
1. Push this folder to a public GitHub repo (e.g. `hal-pk`).
2. Repo → Settings → Pages → Deploy from branch → `main`, root folder.
3. Store: `https://<user>.github.io/hal-pk/`. Admin: `…/admin.html`.

## Import real products (Markaz)
1. ♥ favourite the products in the Markaz app or website.
2. Go to https://www.markaz.app/export-to-store, set your margin and download the Shopify CSV.
3. Admin → Import → drop the CSV → select → **Add selected to catalogue**.
4. Products tab: tick the problem chips, add a video link (YouTube / Shorts / .mp4) and mark the best ones as Featured. Then **Remove demo products**.
5. Publish tab → **Publish now**. You need a fine-grained GitHub token: github.com → Settings → Developer settings → Fine-grained tokens → repo `hal-pk` only → Contents: Read and write.

Any supplier that exports a Shopify-format CSV works the same way (Zambeel and others).

## When an order comes in
The order arrives on WhatsApp with the Markaz **SKU** of each item. Confirm it with the customer, then place it on Markaz with that SKU and choose COD (or prepaid if the customer paid you in advance).

## Orders inbox (optional, free)
Admin → Orders → follow the Google Sheet steps → paste the URL into Settings → Publish.

## Payments
- COD is always on.
- Advance payment by JazzCash, Easypaisa or Raast: turn it on in Settings, add your account details and set the discount.
- Apple Pay, Google Pay and cards need a bank payment gateway with a merchant account (for example Bank Alfalah's online gateway). Add it once you're registered.

## Import by link (easiest)
Admin → Import → paste Markaz product or category links → **Import these products**. The GitHub Action `Import Markaz products` downloads the real photos and details into `img/p/` and `products.json`. Default markup is 35% on the Markaz price, rounded to end in 99. Change prices any time in Admin → Products.
