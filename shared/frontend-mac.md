# Front end walkthrough: Mac native

Used by plan (to decide), start (to set up), and frontend-design (to build the design library). Much of this also applies to iOS; note differences if the user wants an iOS app too.

## Explain first, in plain language

Before asking anything, tell the user how native Mac development differs from web:
- The app is built in Xcode on macOS and runs natively, not in Docker. Docker is used only for servers and development tools (the telemetry stack, any backend).
- Shipping requires an Apple Developer Program membership ($99/year) to sign the app so macOS opens it without warnings.
- Mac users expect apps to follow Apple's Human Interface Guidelines: standard menus, keyboard shortcuts, window behavior, settings window, dark mode.

## Decisions to walk through

For each: options, a recommended default with a one-line reason, then ask what the user prefers and why.

1. **UI framework**: SwiftUI (default; modern, less code) or AppKit (fine-grained Mac behavior SwiftUI lacks). Mixing is common: SwiftUI with AppKit where needed.
2. **Minimum macOS version**: affects which APIs are available (SwiftData needs macOS 14+). Recommend the oldest version the user's audience needs, usually the last two or three.
3. **Local data**
   - SwiftData: least code, integrates with SwiftUI, built-in iCloud sync. Younger, less control over migrations and complex queries. Closed-source but free and part of macOS.
   - GRDB (open-source SQLite wrapper): full SQL, explicit migrations, mature, portable. More code.
   - Core Data: mature, clunkier API; mainly for existing codebases.
   - Plain files or `UserDefaults`: small data and settings only.
4. **Sync**: none, iCloud (CloudKit), or the project's own backend (see `backend.md` and `connecting.md`). Note: iCloud sync rules out a web or Windows version later unless a backend is added.
5. **Distribution**
   - Mac App Store: easy installs, automatic updates, Apple handles payments. App runs in a strict sandbox, goes through review, Apple takes a cut.
   - Direct download: sign with Developer ID, notarize with Apple's automated check, update with Sparkle (open source). More freedom; you handle payments and hosting.
6. **Telemetry in shipped builds**: off, opt-in, or crash reports only. If on, it needs a collector the user hosts, a privacy policy, and (for the App Store) accurate privacy labels. Development telemetry is always on and local.

Experiment-settled questions (prototype, don't ask): whether SwiftUI can do a specific interaction, SwiftData performance with the expected data size, startup time.

## How it runs

- Xcode project (or Swift Package with an app target) at `apps/mac/`.
- Debug builds point at `http://localhost:<port>` for any backend; release builds point at the production URL. Use a build configuration setting (e.g. an `.xcconfig` value read from Info.plist), never a hard-coded URL in code.
- Sandboxed apps (all App Store apps) need the "Outgoing Connections (Client)" entitlement to call any API.
- App Transport Security requires HTTPS in release builds. Allow plain HTTP only for `localhost` in debug.

## Tooling start sets up

| Check | Tool |
|---|---|
| Unit | Swift Testing (or XCTest) |
| UI / end-to-end | XCUITest |
| Lint | SwiftLint |
| Format | swift-format |
| Types | The Swift compiler (build must pass with warnings treated as errors where practical) |
| Build from the command line | `xcodebuild` |
| CI | GitHub Actions `macos-*` runners |

Data-layer tests use an in-memory store (SwiftData `ModelConfiguration(isStoredInMemoryOnly: true)` or an in-memory GRDB database).

## Telemetry

- opentelemetry-swift SDK, exporting OTLP to the local Collector in debug builds.
- Instrument app launch, each user action that does work, and every network call.
- Propagate W3C `traceparent` headers on API calls so app actions link to backend spans.
- Release builds follow the shipped-telemetry decision; default to off.

## Design library (frontend-design)

- Colors and fonts in the asset catalog (named colors with light/dark variants).
- Reusable SwiftUI `ButtonStyle`, `LabelStyle`, view modifiers, and spacing constants in a `DesignSystem` module.
- Xcode previews for every component; frontend-design screenshots them for the user.
- Prototypes differ in accent color, density, typography and layout, not by reinventing standard controls.

## Walking skeleton contribution

One window with one button that does the app's core action (calls the API if there is a backend, or writes to local storage if not). The XCUITest smoke test clicks it and asserts the result; in debug, the trace appears in Tempo.
