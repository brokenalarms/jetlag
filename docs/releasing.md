# Releasing

Jetlag ships as a DMG from the GitHub releases page, which the website's Download
button links to. For macOS to open it without a Gatekeeper warning, the app has to be
signed with a Developer ID certificate, with the hardened runtime, and the DMG
notarized by Apple and stapled. `make release` does all of that in one step, on a Mac
with Xcode.

## One-time setup

1. **Apple Developer Program membership.** Developer ID certificates and notarization
   need a paid membership on the Apple ID that signs.
2. **A Developer ID Application certificate in the login keychain.** In Xcode:
   Settings → Accounts → select the team → Manage Certificates → + → Developer ID
   Application. Check it with:

   ```bash
   security find-identity -v -p codesigning | grep "Developer ID Application"
   ```

3. **Notary credentials in the keychain**, under the profile name `jetlag-notary`.
   Make an app-specific password at account.apple.com (Sign-In and Security →
   App-Specific Passwords), then:

   ```bash
   xcrun notarytool store-credentials jetlag-notary \
     --apple-id YOUR_APPLE_ID --team-id YOUR_TEAM_ID
   ```

   It asks for the app-specific password and keeps it in the keychain, so nothing
   secret goes in the repository or on the command line. Another profile name works
   too: set `JETLAG_NOTARY_PROFILE`.

## Each release

```bash
make release VERSION=1.0.0
```

`macos/BuildScripts/release.sh` checks the certificate and the notary profile first,
then:

1. archives the Release build with that version and a build number (the number of
   commits on HEAD, or `BUILD_NUMBER=` to set it), with the free-tier limit in place;
2. signs every Mach-O inside the app with the Developer ID, the hardened runtime and
   a secure timestamp, innermost first — this includes the vendored `tag` binary and
   PyYAML's compiled extension that the bundled scripts bring, which Xcode's export
   does not sign — and then the app;
3. packages and signs `dist/Jetlag.dmg`;
4. submits it to Apple's notary service and waits; on a rejection it prints Apple's
   log and stops without stapling;
5. staples the ticket and checks the DMG with `spctl`.

With more than one Developer ID certificate in the keychain, pick one:
`macos/BuildScripts/release.sh --version 1.0.0 --identity "Developer ID Application: …"`.

Before publishing, copy the DMG to another Mac (or another user account), open it and
launch Jetlag: it should open with no warning beyond the usual first-launch prompt.

## Publishing

```bash
gh release create v1.0.0 dist/Jetlag.dmg --title "Jetlag 1.0.0" --notes "…"
```

The asset keeps the name `Jetlag.dmg` in every release, so
`https://github.com/brokenalarms/jetlag/releases/latest/download/Jetlag.dmg` always
downloads the newest one.

## Testing the script

`make test-release` runs `macos/BuildScripts/tests/` against stand-ins for codesign,
xcrun, hdiutil and the rest, on any platform; CI runs it on every pull request.
