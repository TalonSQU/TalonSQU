# Visual identity

[Русский](README.md) · **English**

[Developer profile](../README.en.md)

## Concept

Technical minimalism. A geometric emblem made of two connected outlines represents the interconnection of software components; teal and violet accents establish a consistent visual language. The TalonSQU name is shared by both languages. Project information remains accessible README text.

## Files

| File | Purpose |
| --- | --- |
| [talonsqu-dark.svg](talonsqu-dark.svg) | Dark banner and fallback image |
| [talonsqu-light.svg](talonsqu-light.svg) | Light banner |

Both files are editable static 1000 × 240 SVGs, without scripts, external fonts, raster images, animation, or network dependencies.

## Palette

| Role | Dark theme | Light theme |
| --- | --- | --- |
| Background | `#0C1424` — `#182139` | `#F7FAFC` — `#E6EDF9` |
| Text | `#F3F7FF` | `#17243B` |
| Teal | `#5CE1E6` | `#0B6973` |
| Violet | `#B6A1FF` | `#6545C3` |

## Project cards

Six cards in `projects/` link directly to the respective public repositories. Each has a dark and light SVG variant, 440 × 112. Project names are not translated; text alternatives are localized in the overview and full portfolio pages. The geometric icons are original, with no third-party logos. Three flagship cards are integrated into outcome blocks on the overview; the six-card grid remains in the full portfolio. Graphics do not replace text and evidence. The flagship cards use distinct geometric motifs: TESSERA's modular grid, the 21% percent symbol, and YAPLIX's pixel form. The other cards retain their original motifs. Short technical subtitles are shared across languages. TESSERA has an accent border; overview cards are 440 px wide and scale through GitHub. Essential information and limitations remain in text even at narrow image widths.

| Project | Dark theme | Light theme |
| --- | --- | --- |
| TESSERA | [SVG](projects/tessera-dark.svg) | [SVG](projects/tessera-light.svg) |
| 21% | [SVG](projects/21percent-dark.svg) | [SVG](projects/21percent-light.svg) |
| YAPLIX | [SVG](projects/yaplix-dark.svg) | [SVG](projects/yaplix-light.svg) |
| tinvest-devkit | [SVG](projects/tinvest-devkit-dark.svg) | [SVG](projects/tinvest-devkit-light.svg) |
| ScopeAnchor | [SVG](projects/scopeanchor-dark.svg) | [SVG](projects/scopeanchor-light.svg) |
| FlowParity | [SVG](projects/flowparity-dark.svg) | [SVG](projects/flowparity-light.svg) |

## Maintenance

The overview and full portfolio pages use the same assets through `picture` and `prefers-color-scheme`; the fallback image is dark. Update both themes consistently, retain text alternatives in the document language, and check readability on narrow screens. Do not embed statistics or unverified claims in graphics.

Mechanism support: [GitHub documentation](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github).
