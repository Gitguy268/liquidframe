# Changelog

## Unreleased — 2026-10-17

- Add the optional Face details model pack (81 MB): apparent expression, closed eyes and face quality, through UniFace. Smart albums can filter on Expression and Eyes, and a person's cover is now the best visible face unless you chose one. People groups and names do not change.
- Add Blur faces to Retouch, with a strength that follows the size of each face.
- Fix clone and pixelate retouch, which failed on larger JPEG photos, and retouch that slowed down sharply with every blur or pixelate stroke.
- Replace `opencv-python-headless` with `opencv-python`, which UniFace needs. Setup removes the old one. Python 3.15 is not supported yet.
- Add the separately licensed Ente Photobook companion to Projects, with a library-selection handoff, edited PNG copies, browser persistence, cropping/captions/layouts, preview and PDF/PNG exports.
- Serve all companion assets locally, disable cloud import, retain its license and offer corresponding source. Reject hidden items, trash and videos at both import boundaries.

## 0.2.0 — 2026-10-15 (development preview)

- Rename to LiquidFrame with compatible launch/data paths and protected catalog migration.
- Neutral light/dark Photos-style library, compact toolbar, collapsible persistent sidebar, separate viewer, information panel, saved navigation, large selections, and bounded gallery.
- Extended metadata, smart/nested albums, action history, catalog trash, Argon2id private views, and immutable library contexts.
- Advanced float photo adjustments, crop handles, source-coordinate retouch, manual face selection, optional darktable XMP processing, and local AI results.
- Local OCR, pet/object suggestions, sampled video search, Natural Earth offline places, and curation.
- Video processing/proxies, Live Photo stacks/effects, expanded new-copy exports, slideshow projects/playback/video, and PDF printing.
- Optional Swift PhotoKit/depth bridge; capability gates and network retrieval disabled.
- Regression checks for migration, privacy, history, source revisions, video/audio, OCR, slideshow/print, and large-catalog browsing.

See FEATURE-STATUS.md for limitations and pending work. This is not a declaration that every requested feature has been completed or verified on all platforms.
