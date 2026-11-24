# Project typography

Noto Sans CJK SC Regular and Bold, extracted from the supplied NotoSansCJK
TTC files (SC face, index 2). Both faces retain all 44,810 Unicode mappings.
No third-party font requests are made.

## Loading

Each weight has a small Latin/punctuation subset, a common Chinese subset
(GB2312 level 1 plus CJK punctuation and full-width forms), and additional
Unicode-range subsets. Ranges do not overlap. English pages request only the
Latin subsets; common Chinese text adds one common subset per used weight.
Other characters still use the supplied font, loaded on demand.

`font-display: swap` keeps text visible with system fallback while fonts load.
The v2 filenames separate these assets from previously cached 1024-codepoint
blocks. The browser only requests the subsets needed by visible text; it does
not download the entire font set at startup. This reduces font request fan-out,
but does not guarantee fast access on a stalled or remote filesystem.

## Rebuild

Use `scripts/build_ui_fonts.py --source SOURCE_DIR --output STAGING_DIR`
with fontTools and Brotli available. SOURCE_DIR contains full SC faces named
`NotoSansCJKsc-Regular.woff2` and `NotoSansCJKsc-Bold.woff2`. The build validates
that subset character maps are disjoint and exactly cover each original face.
Review the staging report, then install only the WOFF2 files and fonts.css here.
Keep staging reports and original supplied fonts outside the repository.

© 2014-2021 Adobe (http://www.adobe.com/).

This Font Software is licensed under the SIL Open Font License, Version 1.1. This Font Software is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the SIL Open Font License for the specific language, permissions and limitations governing your use of this Font Software.

License: https://openfontlicense.org/open-font-license-official-text/
