/**
 * Product facts the site repeats in several sections. Change them here only.
 *
 * The free-file limit and the buy address come from design/product.json, which
 * the macOS app is also held to (LicenseStoreTests).
 */
import product from '../../design/product.json' with { type: 'json' }

export const PRICE = '$29'
export const BUY_URL = product.buyUrl
export const FREE_FILE_LIMIT = product.freeFileLimit
export const PADDLE = product.paddle

export const REPO_URL = 'https://github.com/brokenalarms/Jetlag'
export const DOWNLOAD_URL = `${REPO_URL}/releases/latest`
export const SUPPORT_URL = `${REPO_URL}/issues`
