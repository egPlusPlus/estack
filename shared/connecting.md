# Connecting front ends to the backend

Used by plan and start when there is at least one front end and the project's own backend.

## Decisions to walk through

1. **API contract**: one OpenAPI spec at `api/openapi.yaml` is the source of truth. Recommend spec-first (write the spec, generate server stubs or validate against it) or code-first (generate the spec from the framework) based on the backend framework's strengths.
2. **Generated clients**: generate a typed client for each front end from the spec.
   - Swift: Apple's swift-openapi-generator (open source)
   - TypeScript: openapi-typescript or orval
   CI regenerates clients and fails if they differ from what's committed.
3. **Auth between client and server**
   - Web: session cookies (simplest for same-origin) or tokens.
   - Native: OAuth 2.0 / OIDC with PKCE through the system browser (`ASWebAuthenticationSession` on Apple), tokens stored in the Keychain.
   - Sign in with Apple if a Mac/iOS app offers third-party login on the App Store.
4. **Versioning**: how breaking API changes reach clients that haven't updated (native apps can't be updated instantly). Default: additive changes only, versioned paths (`/v1/`) for breaking ones.
5. **Environments**: debug builds and local web point at `localhost`; release builds at the production URL. Never hard-code URLs in code.

## Tracing across the boundary

- Every front end injects W3C `traceparent` on API calls; the backend extracts it.
- One user action shows up in Tempo as one trace: front-end span → HTTP span → database span.
- The smoke test asserts this: it triggers the walking-skeleton action, then queries Tempo for a trace containing spans from both the front end's and the backend's `service.name`.

## CI checks

- Contract test: backend responses validate against the spec.
- Client freshness: regenerated clients match committed ones.
- Breaking-change check on the spec (e.g. oasdiff) on PRs that change `api/openapi.yaml`.

## Walking skeleton

One action in each front end → one API call → one database write → one connected trace.
