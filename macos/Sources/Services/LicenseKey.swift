import CryptoKit
import Foundation

/// What a valid Jetlag Pro key says about itself.
struct License: Equatable {
    /// What the key was issued for: a Paddle transaction, or `beta-…` for a tester.
    let id: String
    /// Who the key is shown as licensed to, if anyone.
    let licensee: String?
    /// The day it was issued, as YYYY-MM-DD.
    let issued: String
}

enum LicenseKeyError: Error, Equatable {
    /// The app has no public key yet (design/product.json's licensePublicKey is empty).
    case notConfigured
    case malformed
    case badSignature
    case unsupportedVersion
    case wrongProduct
}

/// Reads and checks a Jetlag Pro key on the Mac, with no network: `JL1.<payload>.<signature>`,
/// where the payload is base64url JSON and the signature is Ed25519 over its bytes. The signer
/// is web/licensing/license.mjs; LicenseKeyTests holds this reader to the same
/// design/license-fixtures.json that the web tests hold the signer to.
enum LicenseKey {
    static let prefix = "JL1."
    static let product = "jetlag-pro"

    static func verify(_ key: String, publicKey base64: String) -> Result<License, LicenseKeyError> {
        guard let raw = Data(base64Encoded: base64), raw.count == 32,
              let publicKey = try? Curve25519.Signing.PublicKey(rawRepresentation: raw)
        else { return .failure(.notConfigured) }

        // Keys are pasted from mail, which can wrap them across lines.
        let text = String(String.UnicodeScalarView(
            key.unicodeScalars.filter { !CharacterSet.whitespacesAndNewlines.contains($0) }))
        guard text.hasPrefix(prefix) else { return .failure(.malformed) }

        let parts = text.dropFirst(prefix.count).split(separator: ".", omittingEmptySubsequences: false)
        guard parts.count == 2,
              let payload = base64URLDecode(parts[0]),
              let signature = base64URLDecode(parts[1])
        else { return .failure(.malformed) }

        guard signature.count == 64, publicKey.isValidSignature(signature, for: payload)
        else { return .failure(.badSignature) }

        guard let object = (try? JSONSerialization.jsonObject(with: payload)) as? [String: Any]
        else { return .failure(.malformed) }
        guard (object["v"] as? Int) == 1
        else { return .failure(.unsupportedVersion) }
        guard (object["product"] as? String) == product
        else { return .failure(.wrongProduct) }
        guard let id = object["id"] as? String, !id.isEmpty
        else { return .failure(.malformed) }

        return .success(License(
            id: id,
            licensee: object["to"] as? String,
            issued: object["issued"] as? String ?? ""))
    }

    /// Base64url without padding, as the signer writes it; nil for anything else.
    static func base64URLDecode<S: StringProtocol>(_ text: S) -> Data? {
        let allowed = CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")
        guard !text.isEmpty, text.unicodeScalars.allSatisfy({ allowed.contains($0) }) else { return nil }
        var standard = String(text)
            .replacingOccurrences(of: "-", with: "+")
            .replacingOccurrences(of: "_", with: "/")
        while standard.count % 4 != 0 { standard += "=" }
        return Data(base64Encoded: standard)
    }
}
