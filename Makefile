# Jetlag — build system
#
# Prerequisites (install via Homebrew):
#   brew install xcodegen
#
# Usage:
#   make generate      — generate Xcode project from macos/project.yml
#   make test-scripts  — run script tests (works on Linux and macOS)
#   make test-macos    — run Swift unit tests (macOS only, requires Xcode)
#   make test-web      — build the marketing site and run its tests
#   make test-design   — check colour sets match design/tokens.json and test the generator
#   make test          — run all tests available on this platform
#   make lint          — ruff and pyrefly over scripts/
#   make check         — lint, then test
#   make               — build the Release app for this Mac into dist/Jetlag.app (unlocked)
#   make build         — build Debug app into build/derived (quick iteration, unlocked)
#   make archive       — build the shipping Release archive (build/Jetlag.xcarchive)
#   make dmg           — package the shipping app (free-tier limit in place) into dist/Jetlag.dmg
#   make release VERSION=1.0.0 — archive, sign with Developer ID, notarize and staple dist/Jetlag.dmg
#   make test-release  — test the release script against stand-in tools (any platform)
#   make clean         — remove build artifacts and dist/
#
# Code signing:
#   With a "Developer ID Application" certificate in the keychain, the app is
#   exported for Developer ID distribution (macos/ExportOptions.plist). Without
#   one it keeps the archive's local signing: it runs on this Mac but cannot be
#   notarized or handed to anyone else.
#
# Releasing (Developer ID signing, notarization and stapling in one step):
#   make release VERSION=1.0.0
#   One-time setup and publishing are in docs/releasing.md.

APP_NAME        := Jetlag
SCHEME          := $(APP_NAME)
MACOS_DIR       := macos
BUILD_DIR       := build
DERIVED_DIR     := $(BUILD_DIR)/derived
ARCHIVE         := $(BUILD_DIR)/$(APP_NAME).xcarchive
ARCHIVED_APP    := $(ARCHIVE)/Products/Applications/$(APP_NAME).app
LOCAL_ARCHIVE   := $(BUILD_DIR)/$(APP_NAME)-local.xcarchive
LOCAL_ARCHIVED_APP := $(LOCAL_ARCHIVE)/Products/Applications/$(APP_NAME).app
RELEASE_DIR     := $(BUILD_DIR)/release
RELEASE_APP     := $(RELEASE_DIR)/$(APP_NAME).app
EXPORT_DIR      := $(BUILD_DIR)/export
EXPORT_PLIST    := $(MACOS_DIR)/ExportOptions.plist
DIST_DIR        := dist
DIST_APP        := $(DIST_DIR)/$(APP_NAME).app
DMG_STAGING     := $(BUILD_DIR)/dmg-staging
DMG_PATH        := $(DIST_DIR)/$(APP_NAME).dmg

# A build outside the main checkout must never be able to pass itself off as the
# installed Jetlag — same bundle id, product name and Application Support folder
# would mean shared UserDefaults, a shared Launch Services registration and a
# shared profiles file. Every linked worktree (.ralph/, .claude/worktrees/, any
# other) therefore builds "Jetlag Dev" with bundle id com.daniellawrence.Jetlag.dev;
# the pre-build guard in macos/BuildScripts/guard-worktree-identity.sh rejects one
# that does not. A linked worktree's git dir differs from the repository's.
GIT_DIR        := $(shell git rev-parse --path-format=absolute --git-dir 2>/dev/null)
GIT_COMMON_DIR := $(shell git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
ifneq ($(GIT_DIR),$(GIT_COMMON_DIR))
DEV_IDENTITY := JETLAG_BUNDLE_SUFFIX=.dev JETLAG_PRODUCT_SUFFIX=" Dev"
endif

# The app built by plain `make` is for the developer's own use: it compiles in
# JETLAG_LOCAL_BUILD, which LicenseStore treats like a debug build. Only `make dmg`
# produces the build that ships.
LOCAL_UNLOCK := SWIFT_ACTIVE_COMPILATION_CONDITIONS='$$(inherited) JETLAG_LOCAL_BUILD'

# `make archive VERSION=1.0.0 BUILD_NUMBER=42` stamps the version people see and the
# build number; without them the archive keeps project.yml's.
VERSION_FLAGS := $(if $(VERSION),MARKETING_VERSION=$(VERSION)) $(if $(BUILD_NUMBER),CURRENT_PROJECT_VERSION=$(BUILD_NUMBER))

.PHONY: all generate test test-scripts test-macos test-web test-design test-release lint check ralph-verify build archive local-archive app release-app dmg release clean

all: app

## Generate Xcode project from project.yml (requires: brew install xcodegen)
generate:
	cd $(MACOS_DIR) && xcodegen generate

# Fresh checkouts and worktrees have no venv; bootstrap one so test runs are
# self-contained instead of depending on whichever pytest PATH offers. The
# stamp re-installs deps whenever a requirements file changes.
# --clear because scripts/lib/ensure-venv.sh may already have built this venv with
# a different Python: without it, venv keeps that interpreter's bin/python3, which
# the wrappers exec, while pip and pytest move to the new one and its packages.
PYTEST := scripts/.venv/bin/pytest
VENV_STAMP := scripts/.venv/.deps-stamp

$(VENV_STAMP): scripts/requirements.txt scripts/requirements-dev.txt
	python3 -m venv --clear scripts/.venv
	scripts/.venv/bin/pip install --quiet -r scripts/requirements.txt -r scripts/requirements-dev.txt
	touch $(VENV_STAMP)

## Run script tests (any platform); tests are profile-isolated so they parallelize
# stdin comes from /dev/null: under a supervisor that runs make in its own
# process group on a tmux tty (the ralph loop), any child that reads the
# inherited terminal gets the whole group SIGTTIN-suspended — the suite then
# hangs frozen until the supervisor's timeout, looking like a test hang.
test-scripts: $(VENV_STAMP)
	$(PYTEST) scripts/tests/ -x -n auto < /dev/null

## Run Swift unit tests (macOS only, requires Xcode)
# No xcpretty pipe: when xcpretty is missing the old `| xcpretty || xcodebuild`
# fallback silently ran the entire suite twice.
test-macos: generate
	xcodebuild \
		-scheme $(SCHEME) \
		-configuration Debug \
		-derivedDataPath $(DERIVED_DIR) \
		-project $(MACOS_DIR)/$(APP_NAME).xcodeproj \
		-quiet \
		$(DEV_IDENTITY) \
		test < /dev/null

## Lint and type-check the scripts
lint: $(VENV_STAMP)
	scripts/.venv/bin/ruff check scripts
	scripts/.venv/bin/pyrefly check --python-interpreter-path scripts/.venv/bin/python3

## Test and build the marketing site
test-web:
	npm ci --prefix web --no-audit --no-fund
	npm run build --prefix web
	npm test --prefix web

## Colour sets must match design/tokens.json; generator has its own tests
test-design:
	python3 design/generate-colorsets.py --check
	python3 -m unittest discover -s design/tests

## The release script against stand-in signing and notary tools (any platform)
test-release:
	python3 -m unittest discover -s macos/BuildScripts/tests

## Run all tests available on this platform
test: test-scripts test-web test-design test-release
ifeq ($(shell uname),Darwin)
test: test-macos
endif

## Lint, then run every test available on this platform
check: lint test

## Test-based verification for the ralph loop (per-task baseline = the full suite)
ralph-verify: test

## Build Debug app into build/derived (quick iteration)
build: generate
	xcodebuild \
		-scheme $(SCHEME) \
		-configuration Debug \
		-derivedDataPath $(DERIVED_DIR) \
		-project $(MACOS_DIR)/$(APP_NAME).xcodeproj \
		-quiet \
		$(DEV_IDENTITY) \
		build

## Create the Release archive that ships, with the free-tier limit in place
archive: generate
	xcodebuild \
		-scheme $(SCHEME) \
		-configuration Release \
		-archivePath $(ARCHIVE) \
		-project $(MACOS_DIR)/$(APP_NAME).xcodeproj \
		-quiet \
		$(VERSION_FLAGS) \
		archive < /dev/null

## Create a Release archive for this Mac, which starts unlocked
local-archive: generate
	xcodebuild \
		-scheme $(SCHEME) \
		-configuration Release \
		-archivePath $(LOCAL_ARCHIVE) \
		-project $(MACOS_DIR)/$(APP_NAME).xcodeproj \
		-quiet \
		$(LOCAL_UNLOCK) \
		archive < /dev/null

## Place this Mac's Release app at dist/Jetlag.app
# ditto, not cp -r: it keeps the bundle's symlinks and extended attributes, which
# the code signature covers.
app: local-archive
	@rm -rf "$(DIST_APP)"
	@mkdir -p "$(DIST_DIR)"
	@ditto "$(LOCAL_ARCHIVED_APP)" "$(DIST_APP)"
	@codesign --verify --deep --strict "$(DIST_APP)"
	@echo ""
	@echo "App ready (unlocked, for this Mac only): $(DIST_APP)"

## Export the shipping app to build/release/Jetlag.app
release-app: archive
	@rm -rf "$(RELEASE_APP)" "$(EXPORT_DIR)"
	@mkdir -p "$(RELEASE_DIR)"
	@if security find-identity -v -p codesigning | grep -q "Developer ID Application"; then \
		xcodebuild \
			-exportArchive \
			-archivePath $(ARCHIVE) \
			-exportPath $(EXPORT_DIR) \
			-exportOptionsPlist $(EXPORT_PLIST) \
			-quiet < /dev/null && \
		ditto "$(EXPORT_DIR)/$(APP_NAME).app" "$(RELEASE_APP)"; \
	else \
		echo "No Developer ID Application certificate in the keychain: keeping the archive's local signing (runs on this Mac only)."; \
		ditto "$(ARCHIVED_APP)" "$(RELEASE_APP)"; \
	fi
	@codesign --verify --deep --strict "$(RELEASE_APP)"

## Package the shipping app into a DMG
dmg: release-app
	@echo "Creating DMG..."
	@rm -rf "$(DMG_STAGING)" "$(DMG_PATH)"
	@mkdir -p "$(DIST_DIR)" "$(DMG_STAGING)"
	@ditto "$(RELEASE_APP)" "$(DMG_STAGING)/$(APP_NAME).app"
	@ln -s /Applications "$(DMG_STAGING)/Applications"
	hdiutil create \
		-volname "$(APP_NAME)" \
		-srcfolder "$(DMG_STAGING)" \
		-ov \
		-format UDZO \
		"$(DMG_PATH)"
	@rm -rf "$(DMG_STAGING)"
	@echo ""
	@echo "DMG ready: $(DMG_PATH)"
	@echo ""
	@echo "To notarize for Gatekeeper-free distribution:"
	@echo "  xcrun notarytool submit $(DMG_PATH) --apple-id YOU@example.com --team-id XXXXXXXXXX --password @keychain:AC_PASSWORD"
	@echo "  xcrun stapler staple $(DMG_PATH)"

## Archive, sign with Developer ID, notarize and staple dist/Jetlag.dmg
# macos/BuildScripts/release.sh does the work; docs/releasing.md has the setup.
release:
	@test -n "$(VERSION)" || { echo "error: pass the version, e.g. make release VERSION=1.0.0"; exit 1; }
	macos/BuildScripts/release.sh --version "$(VERSION)" $(if $(BUILD_NUMBER),--build "$(BUILD_NUMBER)")

## Remove all build artifacts
clean:
	rm -rf $(BUILD_DIR) $(DIST_DIR)
	rm -rf $(MACOS_DIR)/$(APP_NAME).xcodeproj
