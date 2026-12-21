# Licensing

Jetlag Pro is unlocked by a licence key. A key is signed, not stored: it carries a
small payload (what it was issued for, who to, when) and an Ed25519 signature over it.
The app holds only the public key and checks a key on the Mac with no network, so a key
pasted on a trip with no signal still unlocks Pro, and there is no licence server or
database to run.

- **Signer:** `web/licensing/license.mjs`, with a command-line tool in
  `web/licensing/cli.mjs`. The site's checkout function will use the same module to
  issue a key for each Paddle sale.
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

## Limits

A key can't be withdrawn once issued: the app never asks a server. The repository is
public, so anyone can also build an unlocked copy themselves. Both are the usual trade
for an offline check, and neither changes what an honest buyer does.
