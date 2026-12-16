# Repository monitor styles

Both styles build on the dark palette from the Machinekind brand book,
first edition, August 2026. They share the page structure,
[colours and behaviour](static/base.css), and each sets its own type and
layout. The monitor serves all assets locally.

| Style | Start | Type and layout |
| --- | --- | --- |
| [Terminal](static/styles/terminal.css) | `pixi run repo-monitor` | IBM Plex Mono on a character grid |
| [Editorial](static/styles/editorial.css) | `pixi run repo-monitor --style editorial` | Display titles, IBM Plex Sans text and IBM Plex Mono data |

## Colour and contrast

| Colour | Value | Use in the monitor |
| --- | --- | --- |
| Ink | `#0d0f10` | Page and dialog background |
| Ink shades | `#2b3234`, `#4e5558`, `#6b7376` | Labels, controls and borders |
| Surface | `#1d2224` | Column headings and secondary panels |
| Slate | `#354044` | Repository group headings |
| Warm highlight | `#322326` | Row under the pointer or keyboard focus |
| Paper | `#ffffff` | Text on red and inverted labels |
| Red | `#bd3e3e` | Project owner or editorial masthead, selection and solid status labels |
| Deep red | `#9c2f2f` | Hover on a red surface |
| Soft red | `#d86a6a` | Merge dots and warning borders |
| Coral | `#f48f8f` | PR and issue numbers, manifest shortcuts, keyboard focus and the main graph lane |
| Light red | `#ff7777` | Errors, failed checks and requests for changes |
| Amber | `#e6bc76` | Pending checks, review requests and updates to dependencies |
| Mint | `#8bc9aa` | Approvals and passed checks |
| Steel blue | `#8da7bd` | Branch labels outside the default branch and a secondary graph lane |

On ink, use white at 92%, 72% and 56% opacity for primary, secondary and
muted text. Set dividers to 16%. On red, use 100% and 94% white for text
and 34% for dividers.
Reserve brand red on ink for graphical accents. Give review and build
states explicit labels so they remain clear without colour. Both
[font subsets](static/fonts) of each typeface are required for Latin and
Polish text. Use the Machinekind [favicon](static/icon.svg) for the
browser tab.

Underline external text links. Keep names and usernames neutral so that
the title and item number stand out in each row. Reserve the standalone
arrow for dependency shortcuts. Local actions use a background highlight.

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

## Editorial

- **Big Shoulders Display 500** sets uppercase view titles. Keep at least
  0.96 line height for wrapped titles with Polish diacritics.
- **IBM Plex Sans 400 and 500** sets descriptions, issue and pull request
  titles, and small section headings.
- **IBM Plex Mono 400 and 500** sets repository names, the commit log,
  dates, counts and labels. The smallest label is 0.72 rem.

The red masthead carries the [white horizontal logo](static/wordmark.svg)
at 140 px wide or larger. Preserve its proportions and colours. Content
stays within 1320 px. Corners are square and 1 px rules separate groups.
Fields have a bottom rule and a filled row marks the selection. A dot on
each change shows its kind: open for a commit, red for a merge and a
white square for the pin.

## WebTUI

[WebTUI](https://webtui.ironclad.sh/start/installation/) supplies the
[local stylesheet](static/webtui.css). It contains the base, box utility and
badge, button, checkbox, dialog, input, separator and table modules from
`@webtui/css` 0.1.10 in that order. Keep the upstream CSS in its cascade
layers and put overrides in the style sheets.
