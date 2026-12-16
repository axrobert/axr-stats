# AXR Motion v0.2 — experimental profile rendering

An isolated experiment. It does **not** change the WakaTime generator, composite
Action, rank artwork, production site, or profile README. The existing six-hour
WakaTime workflow and its five image references are intentionally untouched.

## What is implemented

- **Repository Atlas**: public repository totals, non-forks, forks, and five
  recently pushed active non-fork projects (the profile repository is excluded
  from the five featured projects, not the totals). A finite traveling pulse
  appears only for a project with an observed public PushEvent.
- **Activity Spectrum**: observed public activity on owned public repositories
  across 30 UTC dates. Bars reflect actual event counts; the overlay plays once
  in chronological order. No synthetic activity, commit totals or dependencies.
- **Commit Terrain** (opt-in CLI): 84 UTC dates of public commit contributions via GraphQL; daily step geometry, active days and daily peak. Contributions from private/internal repositories and restricted nodes are excluded; not all profile contributions. Four additional SVGs. No private aggregate calendar totals are used.
- Dark/light SVGs, static equivalents, and an HTML picture preview supporting
  reduced motion. No scripts, external resources or manually drawn icon assets.
- Standard-library Python, bounded REST requests, no redirects, explicit public
  filtering, pagination, deduplication, escaping, XML checks and atomic file
  replacement after rendering. Failed collection does not generate fake zeroes.

The event feed contains at most 300 events and can be delayed by GitHub.
It is not a complete contribution history. Push events are not commit counts.
Activity for forks is counted only when it belongs to an owned public repo.
We show *non-forks*, not a claim of original authorship. All dates use UTC.
See [GitHub REST events](https://docs.github.com/en/rest/activity/events#list-public-events-for-a-user)
and [public repositories](https://docs.github.com/en/rest/repos/repos#list-repositories-for-a-user).
The public inventory is a point-in-time snapshot; GitHub image proxy caching
means future scheduled refreshes cannot be promised as real time.

## Run locally

Requires Python 3.11+; no new runtime dependencies.

    python -m unittest discover -s tests -p 'test_motion*.py' -v
    python src/motion.py --login demo-user --fixture examples/motion-fixture.json --commit-terrain --output motion-demo
    python src/motion.py --login axrobert --output motion-real
    python src/motion.py --login axrobert --commit-terrain --output motion-real-graphql

The fixture is fictional and explicitly marked DEMO. Real mode uses only
public endpoints; optionally set GITHUB_TOKEN in the environment for
authentication and never paste it into the CLI, output, or configuration.

Open preview.html inside the generated directory. The isolated PR workflow
builds both previews, checks responsive image selection and animation in
Chromium, and uploads artifacts. It has read-only permissions and never
publishes to the profile. Browser QA uses the fictional fixture; it cannot
prove GitHub's image proxy will preserve every animation.

## Before publishing

1. Review the real-data artifact and the dark/light mobile screenshots.
2. Verify the actual GitHub README image proxy renders SMIL and picture
   selection; provide static image links if it does not.
3. Decide on layout and portrait/identity art with the maintainer.
4. Add a separate, least-privilege scheduled consumer workflow in the
   profile repository, starting at 30–60 minutes, with validated outputs,
   content comparison, a cache-busting policy and failure preservation.
5. Preserve the five existing WakaTime references or adapt its validated
   publisher in a separately reviewed change. Do not merge this experiment
   into the live profile automatically.

No scheduled publishing is enabled in this phase. GraphQL requires a token;
REST preview remains usable independently. A failed GraphQL request, truncated
repository grouping or incomplete public connection aborts the combined preview
instead of inventing zero commits. The terrain is intentionally not GitHub's
aggregate calendar, which may include anonymous private activity. See the
[GraphQL contribution fields](https://docs.github.com/en/graphql/reference/users#createdcommitcontribution).
The live PR workflow uses only the read-only repository GITHUB_TOKEN and does
not request a personal access token or private-repository scope. The fixture
uses a fixed fictional 84-day series. A token with insufficient GraphQL access
will fail the GraphQL step, but the earlier REST artifact remains available.

## v0.3 — typographic identity experiment

Use `--identity` to add four standalone SVGs. The AXR wordmark has finite scan-line and underline motion; other logins use their own text. Static variants retain the wordmark. Avatar sampling and automatic gallery synchronization are not implemented in this increment. The experimental gallery is on branch `preview/axr-motion`.

## v0.3.2 — responsive composition and gallery publication

The composition now has a separate 360-unit compact view selected below 480px,
with 620-unit wide rendering elsewhere. Both use full-width images, clearer
metrics, three recent projects, weekly guides and finite, reduced-motion-safe
animation. There are 24 SVG variants with every module enabled.

A push-only job on the exact trusted development branch publishes the validated
real artifact to `preview/axr-motion`. It has a separate write permission,
checks run/commit provenance and SHA-256 for every SVG, refuses demo data, and
never writes to main or to the profile repository. PR runs remain read-only.
Automatic refresh is tied to development pushes for now; no scheduled polling
is installed on the default branch. Actual GitHub media selection still needs
browser verification; direct compact and static links are provided.

## v0.3.3 — Avatar Particle Engine

Run with `--avatar` (alongside `--identity --composition --commit-terrain`) to
add a responsive portrait header. The image is fetched from GitHub's public
avatar CDN using the ID returned by its public user endpoint. An API token is
never forwarded to the image host; redirects are rejected. The bounded raster
is sampled to a 24×24 grid with a circular crop, retaining its sampled RGB and
alpha values. No generated portrait, external image dependency or JavaScript is
embedded in the resulting SVGs. Animated avatars use the first frame.

Particles assemble once over two seconds with deterministic seeded positions,
easing and staggered timing. The static image uses exactly the same final
particles. Reduced-motion media rules preserve the static portrait. The
fixture uses a geometric test pattern and is visibly marked as a demo; no
fixture is published. Errors in the real avatar fetch stop the gallery sync
and preserve the previous approved version. The existing pinned Pillow
runtime dependency is reused. With all modules enabled there are 32 SVGs,
including compact and wide portraits and static versions.

Browser QA verifies transforms, final opacity, responsive picture selection,
text bounds and reduced motion. GitHub's own image proxy may still treat
animation/media conditions differently; direct static and compact links are
available in the gallery. No official profile or WakaTime files are changed.

## v0.3.4 — High-definition particles

Maintainer-selected 48×48 sampling is now the default. A fully opaque circular
crop contains exactly 1,672 particles (transparent source pixels can reduce
that number). Both desktop and compact variants preserve sampled RGB/alpha,
and use slightly closer spacing. Motion uses a maximum of 36 deterministic
8×8 particle cohorts, rather than one SMIL timeline per particle. The final
static portrait remains identical to the animated end state. Compact circle
markup keeps both layers under the existing 250,000-byte SVG budget; a test
covers dense, varied-color, semitransparent samples. The two-second one-shot
formation, reduced-motion behavior and gallery verification are preserved.

## v0.3.5 — Seamless particle choreography

The chosen 48×48 resolution is unchanged. The default animation repeats every
12 seconds: formation, an assembled hold from 2.4s to 9.12s, then staggered
fragment dispersal and a return to the initial positions. Cohort boundaries
are deterministically jittered to avoid rigid square fragments, with curved
waypoints and bounded translations. All 36 or fewer motion tracks share the
same cycle; the first and last keyframes match. The assembled hold uses the
unchanged static portrait, avoiding a double-blended image. No flashing,
external assets or scripts are added. Reduced motion keeps the static image.
Browser QA seeks through both directions and the second cycle, saves three
phase screenshots, and verifies the settled layer. The existing size cap,
static variants, public data filtering and gallery verification are retained.

## v0.3.6 — selectable avatar crop

Use `--avatar-shape circle|square|rounded` to select the main avatar; circle remains default. `--avatar-variants` exports all three in both themes, sizes and motion modes. Square preserves all 2304 samples for opaque images. One particle layer avoids duplicate geometry; transforms are suppressed by reduced-motion CSS. The gallery exposes direct links for each crop. No interactive selector is installed in the official README or existing AXR customizer.

## v0.4 — Repository topology

Use `--topology` for eight responsive language-map variants. Nodes represent eligible owned public repositories, with a cap of 72 visible nodes and seven language lanes. Totals include omitted nodes. Hollow nodes are forks; muted nodes are archived. Pulses indicate observed public push events, not commits. Connections are language membership, never inferred dependencies. Existing avatar variants remain unchanged.

## v0.4.1 — Technical Stack Engine

The gallery renders a curated catalog of 24 original profile PNG icons in five categories, with visible technology names and a responsive HTML grid. The catalog represents declared technologies, not inferred proficiency or live usage. Original URLs are retained; availability of the external images is not guaranteed by offline tests. The existing SVG security policy is unchanged. No profile README changes.

## v0.4.2 — Credentials Engine

Curated catalog of nine original certificate links, grouped by training area with four named institutions. Visible titles link to the original certificate destinations. No dates, hours, professional certification levels or authenticity claims are inferred. Catalog validation rejects duplicate entries and unexpected destinations. Gallery README and responsive HTML share the same catalog. The official profile remains unchanged.
