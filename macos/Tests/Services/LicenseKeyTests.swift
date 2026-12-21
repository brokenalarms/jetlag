import XCTest
@testable import Jetlag

/// Jetlag Pro keys are signed by web/licensing/license.mjs and checked here, on the Mac,
/// with no network. Both sides are held to design/license-fixtures.json (written by
/// `npm run license --prefix web -- fixtures` with a test key), so a key the signer
/// issues is one this reader accepts, and a tampered, foreign or future-format key is
/// refused for the same reason on both sides.
final class LicenseKeyTests: XCTestCase {

    private struct Fixtures: Decodable {
        struct Valid: Decodable { let name: String; let key: String; let id: String; let to: String?; let issued: String }
        struct Invalid: Decodable { let name: String; let key: String; let reason: String }
        let publicKey: String
        let valid: [Valid]
        let invalid: [Invalid]
    }

    static let repoRoot = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent()   // Services
        .deletingLastPathComponent()   // Tests
        .deletingLastPathComponent()   // macos
        .deletingLastPathComponent()   // repo root

    private func fixtures() throws -> Fixtures {
        let url = Self.repoRoot.appendingPathComponent("design/license-fixtures.json")
        return try JSONDecoder().decode(Fixtures.self, from: Data(contentsOf: url))
    }

    /// The fixtures' reasons are the signer's words; this is what each means here.
    private func error(for reason: String) -> LicenseKeyError? {
        switch reason {
        case "not-configured": return .notConfigured
        case "malformed": return .malformed
        case "bad-signature": return .badSignature
        case "unsupported-version": return .unsupportedVersion
        case "wrong-product": return .wrongProduct
        default: return nil
        }
    }

    func testEveryValidFixtureIsAcceptedWithWhatItSays() throws {
        let fixtures = try fixtures()
        XCTAssertFalse(fixtures.valid.isEmpty)
        for fixture in fixtures.valid {
            let expected = License(id: fixture.id, licensee: fixture.to, issued: fixture.issued)
            XCTAssertEqual(LicenseKey.verify(fixture.key, publicKey: fixtures.publicKey), .success(expected), fixture.name)
        }
    }

    func testEveryInvalidFixtureIsRefusedForItsReason() throws {
        let fixtures = try fixtures()
        XCTAssertFalse(fixtures.invalid.isEmpty)
        for fixture in fixtures.invalid {
            let expected = try XCTUnwrap(error(for: fixture.reason), "unknown reason \(fixture.reason)")
            XCTAssertEqual(LicenseKey.verify(fixture.key, publicKey: fixtures.publicKey), .failure(expected), fixture.name)
        }
    }

    /// Until `keygen` has run, the app has no public key and must not accept anything.
    func testWithNoPublicKeyEveryKeyIsRefusedAsNotSetUp() throws {
        let key = try XCTUnwrap(try fixtures().valid.first).key
        XCTAssertEqual(LicenseKey.verify(key, publicKey: ""), .failure(.notConfigured))
    }

    /// LicensePublicKey.swift is written by `keygen` from design/product.json; if the two
    /// ever differed, keys issued by the site would be refused by the app.
    func testTheAppsPublicKeyIsTheOneInTheProductFacts() throws {
        let url = Self.repoRoot.appendingPathComponent("design/product.json")
        let product = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any]
        let key = try XCTUnwrap(product?["licensePublicKey"] as? String, "design/product.json has no licensePublicKey")
        XCTAssertEqual(LicensePublicKey.base64, key)
    }
}
