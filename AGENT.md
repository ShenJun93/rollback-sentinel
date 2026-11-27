# Agent architecture (B01 checkpoint)

Track: Developer Workflow. Goal: unattended first response for a synthetic order service.

Controller observes, checks business evidence, obtains a bounded decision, validates schema and revision, applies an enumerated action, checks actual committed state again. Model has no direct filesystem, SQL, shell or unrestricted network capability. `FixtureModel` is a test double. `GroqModel` is an unverified optional live adapter; exact model selected via environment. No live model results yet. Verifier uses a separate SQLite connection after submission and checks original records. The current sandbox simulates response codes in-process rather than exposing an actual HTTP server.
