# Licensing

Jetlag Pro is unlocked by a licence key. A key is signed, not stored: it carries a
small payload (what it was issued for, who to, when) and an Ed25519 signature over it.
The app holds only the public key and checks a key on the Mac with no network, so a key
pasted on a trip with no signal still unlocks Pro, and there is no licence server or
database to run.

- **Signer:** `web/licensing/license.mjs`, with a command-line tool in
  `web/licensing/cli.mjs`. The site's `/api/license` function uses the same module to
  issue a key for each Paddle sale (see Selling, below).
- **Reader:** `macos/Sources/Services/LicenseKey.swift`; `LicenseStore` keeps a valid
  key in the app's defaults and goes by it alone in the shipping build.
- **Public key:** `licensePublicKey` in `design/product.json`, copied into
  `macos/Sources/Services/LicensePublicKey.swift` by `keygen`. Tests on both sides fail
  if the two differ.
- **Contract:** `design/license-fixtures.json`, keys made with a fixed test key that
  both the web tests and `LicenseKeyTests` must accept or refuse, for the same reason.
  Regenerate it with `npm run license --prefix web -- fixtures` after changing the format.

Key format: `JL1.<payload>.<signature>`, both base64url; the payload is
`{"v":1,"product":"jetlag-pro","id":…,"to":…,"issued":"YYYY-MM-DD"}`, with `to` optional.

## One-time setup

```bash
npm run license --prefix web -- keygen
```

This writes the signing key to `~/.jetlag/license-signing-key` (readable only by you)
and the matching public key into `design/product.json` and `LicensePublicKey.swift`.
Commit those two files. Keep a backup of the signing key somewhere safe, such as a
password manager: losing it means no more keys can be issued that existing installs
accept, and anyone who has it can issue keys. It never goes in the repository.

`keygen` refuses to run again once a public key is set, because a new pair makes every
key already issued stop working. Until it has run, the shipping build refuses every key
and says it can't check keys yet.

## Issuing keys by hand

For testers, replacements and anyone who lost theirs:

```bash
npm run license --prefix web -- issue --id beta-001 --to "Name"
```

The key is printed; send it to them. `--id` is what the key was issued for (use
`beta-…` for testers; a sale's key uses its Paddle transaction). Keys are deterministic,
so issuing the same id, name and date again gives the same key. The tool reads the
signing key from `$JETLAG_LICENSE_SIGNING_KEY` if set, else from the key file
(`--key-file` to choose another), and refuses one that doesn't match the repository's
public key.

`npm run license --prefix web -- check JL1.…` shows what a key says, or why it's refused.

## Selling

Paddle takes the payment and any sales tax as the seller of record. The site's checkout
is `/buy` (`web/buy.html`), the one buy address the website and the app's Buy buttons
share (`buyUrl` in `design/product.json`):

1. `/buy` opens Paddle's checkout for the Pro price.
2. When Paddle reports the checkout completed, the page asks `/api/license?txn=…`
   (`web/netlify/functions/license.mjs`).
3. The function reads that transaction from Paddle's API, never from the browser's
   word. If it is paid and bought Pro, it signs a key from the transaction's id, the
   buyer's name (or email) and the billing day, and the page shows it with a Copy
   button. While Paddle is still taking the payment it answers "unpaid" and the page
   asks again for a few seconds.
4. The page moves to `/buy?txn=…`, so the buyer can come back to the same key: it is
   signed from the transaction, so asking again gives the same key.

### Setting it up

1. Open a Paddle account and create the Jetlag Pro product with a one-time price.
   Start in Paddle's sandbox.
2. In `design/product.json`, set `paddle.environment` (`sandbox` or `production`),
   `paddle.clientToken` (a client-side token: `test_…` in sandbox, `live_…` in
   production) and `paddle.priceId` (`pri_…`). These are public; commit them.
3. In Netlify, under Site configuration → Environment variables, add
   `PADDLE_API_KEY` (an API key with transaction read permission) and
   `JETLAG_LICENSE_SIGNING_KEY` (the contents of `~/.jetlag/license-signing-key`).
   These are secret; they never go in the repository.
4. In Paddle, approve the site's domain for checkout, as Paddle asks before a live
   checkout opens.

Until the token and price are set, `/buy` says Pro isn't on sale yet. Until the
Netlify variables are set and the signing key matches the public key, `/api/license`
answers "not set up" and the page tells the buyer how to get help.

Refunds are done in Paddle. A refunded buyer's key keeps working, as no server is
asked.

## Limits

A key can't be withdrawn once issued: the app never asks a server. The repository is
public, so anyone can also build an unlocked copy themselves. Both are the usual trade
for an offline check, and neither changes what an honest buyer does.
