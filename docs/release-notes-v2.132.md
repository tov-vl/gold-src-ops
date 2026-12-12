# v2.132.0 - Archive trigger source in Operator health

Operators can see whether the last observed automatic Archive came from the
external timer or the GitHub schedule. The API, detail page, health overview
and downloadable report show an unknown source when attribution is unavailable.
Existing success and age fields remain available.

The [stable publication](v2.132-archive-trigger-source.md) reuses the accepted
candidate images. It requires no database migration or game update. The
Archive trigger package follows its own release process.
