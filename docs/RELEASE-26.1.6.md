<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:Copyright-Holder=Transcend Spectrum Inc.
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=genasis
-->
# Golden Gate 26.1.6 release gate

26.1.6 is the final planned release in the 26.1 line. After publication, its
source tag, ISO, update file, and checksums are immutable. Ordinary fixes move
to a later maintained line. A newly discovered severe zero-day may warrant a
separately numbered emergency release; it does not change 26.1.6 in place.

Freeze the 26.1.6 version and source revisions before candidate ISO assembly.
Do not publish or name an ISO as final until all of these are complete for
that exact candidate:

- The manifest, source lock, edition, displayed version, and package revisions agree.
- Source, dependency, licence-boundary, and retained-feature checks pass.
- Changed WebUI code and translations build, and the generated package is checked for inherited product copy.
- The full extracted installer and installed payload pass the case-insensitive branding/provenance gate with every occurrence classified and no unexplained buyer-facing marks.
- A disposable install and an upgrade exercise boot, login, Shell, configuration export, Apps, backup export, dashboard, mail, ZFS feature-upgrade choice without enabling flags, and retained 25.04 controls.
- Corresponding Source, build/install scripts, and required notices are available for the exact image.

Only after those checks pass may the ISO be named and published as 26.1.6.
