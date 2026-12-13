# Repository monitor styles

The [terminal style](static/styles/terminal.css) uses the dark palette from
the Machinekind brand book, first edition, August 2026. The
[behaviour](static/base.css) is kept apart from the look and the layout.
The monitor serves all assets locally.

## Colour and contrast

| Colour | Value | Use in the monitor |
| --- | --- | --- |
| Ink | `#0d0f10` | Page and dialog background |
| Ink shades | `#2b3234`, `#4e5558`, `#6b7376` | Table headers, labels, controls and graph lanes |
| Paper | `#ffffff` | Text on red and inverted labels |
| Red | `#bd3e3e` | Project owner, selection and solid status labels |
| Deep red | `#9c2f2f` | Hover on a red surface |
| Soft red | `#d86a6a` | Links, focus and status text on ink |

On ink, use white at 92%, 72% and 55% opacity for primary, secondary and
muted text. Set dividers to 16%. On red, use 100% and 90% white for text
and 34% for dividers. Soft red on ink has a contrast ratio of 5.66 to 1.
Reserve brand red on ink for graphical accents. Give review and build
states explicit labels so they remain clear without colour. Both
[font subsets](static/fonts) of each typeface are required for Latin and
Polish text. Use the Machinekind [favicon](static/icon.svg) for the
browser tab.

## Terminal

IBM Plex Mono sets every part of the page. Use regular (400) and medium
(500) at one size per viewport. The header identifies the project by
owner and repository.

Size columns and horizontal space in whole character widths (`ch`). Size
rows and vertical space in whole line heights (`lh`). The toolbar and
views share a centred grid of up to 152 columns. When space runs out,
stack the fields or wrap the text. Keep the same font size for labels,
headings, form controls and dialogs.

Place consecutive records on consecutive lines. Use a subtle alternate
background to track a row across columns. A wrapped title or extra fields
on a narrow screen can extend a row. Keep the labels and dates aligned.
On touch screens the grid uses a taller line for interactive targets.

Draw rules through the centre of a cell so the stroke adds no space to
the layout. Use a filled row to mark the selection. Keep the browser's
standard keyboard behaviour and provide visible controls.

In the commit graph each lane occupies one column. Leave a blank column
between lanes when space permits. Connect the centres of cells and extend
vertical lines through wrapped text. Keep pending parents in their columns
when the next page arrives.

## WebTUI

[WebTUI](https://webtui.ironclad.sh/start/installation/) supplies the
[local stylesheet](static/webtui.css). It contains the base, box utility and
badge, button, checkbox, dialog, input, separator and table modules from
`@webtui/css` 0.1.10 in that order. Keep the upstream CSS in its cascade
layers and put overrides in the style sheets.
