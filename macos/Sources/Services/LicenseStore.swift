import Foundation
import Observation

@Observable
final class LicenseStore {
    static let shared = LicenseStore()

    private static let unlockedKey = "jetlag.pro.unlocked"
    private static let licenseKeyKey = "jetlag.pro.licenseKey"

    /// Where the unlocked choice and the key are kept: the app's own defaults, or a
    /// suite of its own in a test, so a test never changes the developer's choice.
    private let defaults: UserDefaults

    /// The key that every Pro key is checked against: LicensePublicKey.base64 in the
    /// app, a fixture's key in a test.
    private let publicKey: String

    var isUnlocked: Bool {
        didSet { defaults.set(isUnlocked, forKey: Self.unlockedKey) }
    }

    /// The licence the stored key carries, if it is valid.
    private(set) var license: License?

    init(
        defaults: UserDefaults = .standard,
        environment: [String: String] = ProcessInfo.processInfo.environment,
        developerBuild: Bool = LicenseStore.isDeveloperBuild,
        publicKey: String = LicensePublicKey.base64
    ) {
        self.defaults = defaults
        self.publicKey = publicKey
        let license = Self.storedLicense(defaults: defaults, publicKey: publicKey)
        self.license = license
        // Assigning in init skips didSet, so an environment override stays for
        // this run only.
        isUnlocked = Self.initialUnlocked(
            environment: environment,
            defaults: defaults,
            developerBuild: developerBuild,
            license: license
        )
    }

    /// Debug builds and the Release build `make` produces for this Mac belong to
    /// the developer; only the build `make dmg` ships carries the free-tier limit.
    #if DEBUG || JETLAG_LOCAL_BUILD
    static let isDeveloperBuild = true
    #else
    static let isDeveloperBuild = false
    #endif

    static func initialUnlocked(
        environment: [String: String],
        defaults: UserDefaults,
        developerBuild: Bool = isDeveloperBuild,
        license: License? = nil
    ) -> Bool {
        // The shipping build is unlocked by a valid key and nothing else: not an
        // environment variable, and not the stored flag, which anyone can write.
        guard developerBuild else { return license != nil }
        // The Jetlag scheme sets JETLAG_PRO_UNLOCKED, but the scheme is a
        // generated, untracked file that can be missing — so a developer build
        // with no stored choice also starts unlocked rather than depending on how
        // it was launched.
        if let override = environment["JETLAG_PRO_UNLOCKED"] {
            return (override as NSString).boolValue
        }
        return defaults.object(forKey: unlockedKey) as? Bool ?? true
    }

    private static func storedLicense(defaults: UserDefaults, publicKey: String) -> License? {
        guard let key = defaults.string(forKey: licenseKeyKey) else { return nil }
        return try? LicenseKey.verify(key, publicKey: publicKey).get()
    }

    /// Files per run on the free tier. design/product.json holds the same number
    /// for the website; LicenseStoreTests keeps the two equal.
    static let freeFileLimit = 50

    /// Where Buy Jetlag Pro goes: the site's checkout. design/product.json holds the
    /// same address for the website; LicenseStoreTests keeps the two equal.
    static let buyURL = URL(string: "https://getjetlag.app/buy")!

    /// Maximum files per run: the free-tier limit, or unlimited once unlocked.
    var fileLimit: Int { isUnlocked ? Int.max : Self.freeFileLimit }

    func exceedsLimit(fileCount: Int) -> Bool {
        fileCount > fileLimit
    }

    // MARK: - Activation

    var isActivating: Bool = false
    var activationError: String?

    /// Checks a key on this Mac, with no network, and unlocks Pro if it is valid.
    /// A valid key is kept, so the app is still unlocked at the next launch.
    func activate(licenseKey: String) async {
        isActivating = true
        activationError = nil
        defer { isActivating = false }

        switch LicenseKey.verify(licenseKey, publicKey: publicKey) {
        case .success(let license):
            defaults.set(licenseKey, forKey: Self.licenseKeyKey)
            self.license = license
            isUnlocked = true
        case .failure(.notConfigured):
            activationError = Strings.Errors.licenseNotSetUp
        case .failure:
            activationError = Strings.Errors.licenseInvalid
        }
    }
}
