import XCTest
@testable import Jetlag

/// A developer build (Debug, or the Release app `make` builds for this Mac) must
/// never gate the developer's own runs, however it was launched — the scheme
/// that carries JETLAG_PRO_UNLOCKED is generated and untracked, so it can be
/// missing. The shipping build must keep the free-tier limit regardless.
final class LicenseStoreTests: XCTestCase {

    private var defaults: UserDefaults!
    private var suiteName: String!

    override func setUp() {
        super.setUp()
        suiteName = "LicenseStoreTests.\(UUID().uuidString)"
        defaults = UserDefaults(suiteName: suiteName)
    }

    override func tearDown() {
        defaults.removePersistentDomain(forName: suiteName)
        super.tearDown()
    }

    func testDebugBuildWithNoSchemeAndNoStoredChoiceIsUnlocked() {
        XCTAssertTrue(LicenseStore.initialUnlocked(environment: [:], defaults: defaults))
    }

    func testStoredDebugToggleChoiceIsHonoured() {
        defaults.set(false, forKey: "jetlag.pro.unlocked")
        XCTAssertFalse(LicenseStore.initialUnlocked(environment: [:], defaults: defaults))
    }

    func testEnvironmentOverrideBeatsStoredChoice() {
        defaults.set(true, forKey: "jetlag.pro.unlocked")
        XCTAssertFalse(LicenseStore.initialUnlocked(
            environment: ["JETLAG_PRO_UNLOCKED": "0"],
            defaults: defaults
        ))
    }

    /// The free tier stops a run of more than 50 files. Unlocking lifts the limit,
    /// and the choice is kept in the store's own defaults, not the app's.
    func testFreeTierLimitsARunUntilUnlocked() {
        let store = LicenseStore(defaults: defaults, environment: [:], developerBuild: false)

        XCTAssertFalse(store.exceedsLimit(fileCount: 50))
        XCTAssertTrue(store.exceedsLimit(fileCount: 51))

        store.isUnlocked = true

        XCTAssertFalse(store.exceedsLimit(fileCount: 10_000))
        XCTAssertTrue(defaults.bool(forKey: "jetlag.pro.unlocked"))
    }

    /// The build customers get cannot be unlocked by an environment variable,
    /// and starts on the free tier.
    func testShippingBuildIgnoresEnvironmentAndStartsLocked() {
        XCTAssertFalse(LicenseStore.initialUnlocked(
            environment: ["JETLAG_PRO_UNLOCKED": "1"],
            defaults: defaults,
            developerBuild: false
        ))
    }

    // MARK: - Activation with a signed key

    private func fixtureKeys() throws -> (publicKey: String, named: String, invalid: String) {
        let url = LicenseKeyTests.repoRoot.appendingPathComponent("design/license-fixtures.json")
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        let valid = try XCTUnwrap(json["valid"] as? [[String: Any]])
        let invalid = try XCTUnwrap(json["invalid"] as? [[String: Any]])
        return (
            try XCTUnwrap(json["publicKey"] as? String),
            try XCTUnwrap(valid.first?["key"] as? String),
            try XCTUnwrap(invalid.first?["key"] as? String)
        )
    }

    /// A buyer pastes their key once: the shipping build unlocks, shows who it is
    /// licensed to, and is still unlocked the next time the app starts.
    func testAValidKeyUnlocksTheShippingBuildAndStaysUnlocked() async throws {
        let keys = try fixtureKeys()
        let store = LicenseStore(defaults: defaults, environment: [:], developerBuild: false, publicKey: keys.publicKey)
        XCTAssertFalse(store.isUnlocked)

        await store.activate(licenseKey: keys.named)

        XCTAssertTrue(store.isUnlocked)
        XCTAssertNil(store.activationError)
        XCTAssertEqual(store.license?.licensee, "Test Person")

        let relaunched = LicenseStore(defaults: defaults, environment: [:], developerBuild: false, publicKey: keys.publicKey)
        XCTAssertTrue(relaunched.isUnlocked)
        XCTAssertEqual(relaunched.license?.id, "txn_01fixture")
    }

    func testAnInvalidKeyLeavesTheFreeTierAndSaysWhy() async throws {
        let keys = try fixtureKeys()
        let store = LicenseStore(defaults: defaults, environment: [:], developerBuild: false, publicKey: keys.publicKey)

        await store.activate(licenseKey: keys.invalid)

        XCTAssertFalse(store.isUnlocked)
        XCTAssertEqual(store.activationError, Strings.Errors.licenseInvalid)
        XCTAssertNil(defaults.string(forKey: "jetlag.pro.licenseKey"))
    }

    /// The stored "unlocked" flag is a preference anyone can write with `defaults`;
    /// the shipping build goes by the key alone.
    func testShippingBuildIgnoresTheStoredFlagWithoutAKey() throws {
        let keys = try fixtureKeys()
        defaults.set(true, forKey: "jetlag.pro.unlocked")
        let store = LicenseStore(defaults: defaults, environment: [:], developerBuild: false, publicKey: keys.publicKey)
        XCTAssertFalse(store.isUnlocked)
    }

    /// A key that stops verifying (say, a key stored before the public key changed)
    /// does not unlock the next launch.
    func testAStoredKeyThatNoLongerVerifiesDoesNotUnlock() throws {
        let keys = try fixtureKeys()
        defaults.set(keys.named, forKey: "jetlag.pro.licenseKey")
        let store = LicenseStore(defaults: defaults, environment: [:], developerBuild: false, publicKey: "")
        XCTAssertFalse(store.isUnlocked)
        XCTAssertNil(store.license)
    }

    func testABuildWithNoPublicKeySaysItCannotCheckKeys() async throws {
        let keys = try fixtureKeys()
        let store = LicenseStore(defaults: defaults, environment: [:], developerBuild: false, publicKey: "")

        await store.activate(licenseKey: keys.named)

        XCTAssertFalse(store.isUnlocked)
        XCTAssertEqual(store.activationError, Strings.Errors.licenseNotSetUp)
    }

    /// The website states the free-tier limit from design/product.json; the app
    /// must enforce the same number.
    func testFreeFileLimitMatchesTheProductFacts() throws {
        let url = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()   // Services
            .deletingLastPathComponent()   // Tests
            .deletingLastPathComponent()   // macos
            .deletingLastPathComponent()   // repo root
            .appendingPathComponent("design/product.json")
        let product = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any]
        let limit = try XCTUnwrap(product?["freeFileLimit"] as? Int, "design/product.json has no freeFileLimit")
        XCTAssertEqual(LicenseStore.freeFileLimit, limit)
    }

    /// The app's Buy buttons and the website's go to the same checkout.
    func testBuyAddressMatchesTheProductFacts() throws {
        let url = LicenseKeyTests.repoRoot.appendingPathComponent("design/product.json")
        let product = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any]
        let buy = try XCTUnwrap(product?["buyUrl"] as? String, "design/product.json has no buyUrl")
        XCTAssertEqual(LicenseStore.buyURL.absoluteString, buy)
    }
}
