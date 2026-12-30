# Repository rules

[한국어](../MAINTAINING.md) | **English**

Rules for anyone adding a build or a document to this repository.

## Every notice in Korean and in English, as separate documents

Every notice (the README, the camera guides, release notes, the release history) is published in Korean and in English. Do not mix both languages in one document. Keep one document per language and link them to each other at the top.

| Korean | English |
|---|---|
| `README.md` | `README_EN.md` |
| `RELEASES.md` | `RELEASES_EN.md` |
| `docs/<name>.md` | `docs/en/<name>.md` |
| `recipes/README.md` | `recipes/README_EN.md` |
| Release page text | That version in `RELEASES_EN.md` (old releases: `docs/en/notes/<tag>.md`) |

- The language line at the top: `**한국어** | [English](English file)` in the Korean document, `[한국어](Korean file) | **English**` in the English one.
- Screens are per language too: `docs/img/` and `docs/img/en/`.
- A release page has only one text, so it is in Korean and links to the English version on its first line. `tool/make_notes.py` writes it.
- Tool strings are written in Korean, with the English in `tool/lang/en.json`.
- `python tool/make_notes.py --check` checks the pairs and the links. If they do not match, no release is made.

## Version numbers

Every firmware build a user sees is called "camera X.Y.Z" (for example E-M1 Mark II 1.2.0). The rule and the numbers used so far are in the [version rule](VERSIONING.md).

- Each camera is counted on its own. A build not checked on a real camera is `X.Y.Z-beta.N`, and N runs in one sequence per camera.
- Work names such as hs3 or t4 stay in the release folder name only. Do not use them in documents, the tool or release notes.
- The converter's own version is written "Tool 1.5.0" (Korean "도구 1.5.0") to keep it apart from firmware versions.
- When you use a new number, add a row to the tables in `docs/VERSIONING.md` and `docs/en/VERSIONING.md`.
- Never change the tag, files or hashes of a release that is already out.
- `tool/set_release.py` and `python tool/make_notes.py --check` check the number format.

## Adding or changing a build

1. `python tool/set_release.py <camera> <release folder> --version <firmware version>` (for a build not checked on a real camera, use a `-beta.N` number and add `--test --note "what changed"`). Never add a firmware BIN.
2. Add a new version at the top of `tool/versions.json`, with the same content and the same number of lines in `ko` and `en`.
3. Update that camera's guide (`docs/`, `docs/en/`) and the tables in both READMEs. Say so when something was not checked on a real camera.
4. Run `python tool/make_notes.py` and commit everything together.
