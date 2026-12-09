---
name: Nightshift
description: A night dispatch board for reviewable local work.
colors:
  night: "#171a17"
  panel: "#222720"
  line: "#424b3d"
  white: "#f0f1e9"
  muted: "#bac2b2"
  lime: "#e1eba0"
  peach: "#edaa84"
  lilac: "#b9aed7"
  ink: "#222a20"
typography:
  display:
    fontFamily: "Bricolage, sans-serif"
    fontSize: "clamp(60px, 6.8vw, 96px)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Bricolage, sans-serif"
    fontSize: "clamp(34px, 3.6vw, 50px)"
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "-0.035em"
  title:
    fontFamily: "Bricolage, sans-serif"
    fontSize: "23px"
    fontWeight: 600
    letterSpacing: "-0.025em"
  body:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.7
  label:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "13px"
    fontWeight: 400
  button:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "14px"
    fontWeight: 600
rounded:
  node: "5px"
  control: "6px"
  review: "14px"
  circle: "50%"
spacing:
  compact: "12px"
  control: "20px"
  panel: "28px"
  column: "50px"
  mobile-section: "65px"
  section: "100px"
components:
  button-primary:
    backgroundColor: "{colors.lime}"
    textColor: "{colors.night}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "13px 20px"
  button-ink:
    backgroundColor: "{colors.night}"
    textColor: "{colors.white}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "13px 20px"
  navigation:
    textColor: "{colors.white}"
    height: "112px"
  preview-badge:
    textColor: "{colors.muted}"
    rounded: "{rounded.node}"
    padding: "4px 8px"
  graph-node:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.white}"
    typography: "{typography.label}"
    rounded: "{rounded.node}"
    padding: "8px 12px"
  graph-node-active:
    backgroundColor: "{colors.lime}"
    textColor: "{colors.night}"
    rounded: "{rounded.node}"
    padding: "8px 12px"
  review-panel:
    backgroundColor: "{colors.night}"
    textColor: "{colors.white}"
    rounded: "{rounded.review}"
  station-active:
    backgroundColor: "{colors.lime}"
    textColor: "{colors.night}"
    rounded: "{rounded.circle}"
    size: "44px"
---

# Design System: Nightshift

## Overview

**Creative North Star: "A night dispatch board"**

Dark olive surfaces, pale chartreuse signals and apricot dawn make technical work feel calm and legible. Routes and linked nodes explain the workflow; typography carries the personality. This records the built static website, not an operating agent dashboard.

**Key Characteristics:**
- Wide, ruled sections with restrained rounding.
- Local SVG diagrams and inspectable sample outcomes.
- Clear separation between an example and actual execution.

## Colors

### Primary
Chartreuse (`lime`) marks actions, active stations, selected nodes and ready outcomes. The installation section uses it as a full surface with dark `ink` text.

### Secondary
Apricot (`peach`) marks dawn, blocked results and keyboard focus. Lilac distinguishes proposals and the third example repository.

### Neutral
`night` is the canvas; `panel` separates selected content and memory. `white` carries headings and primary text, `muted` supporting copy, and `line` rules and boundaries. The unused CSS `day` variable is not part of this recorded palette.

Sidecar tonal ramps are synthesized preview aids, not additional shipped palette tokens.

**The State Has Words Rule.** Pair state color with a readable label; ready, blocked and proposed must remain distinguishable without color.

## Typography

Bricolage Grotesque is self-hosted under the CSS family name `Bricolage`. DM Sans is also self-hosted. Use the former for headings and the wordmark, the latter for explanations and controls. Both fall back to sans-serif.

The frontmatter records the desktop hierarchy. Mobile display type uses `clamp(48px, 10vw, 76px)`; section headings settle at 36px, and body copy at 15px. Explanatory paragraphs use roughly 55–65ch where constrained. Labels are ordinary text below or alongside their content, not decorative headings. Times and station numbers use tabular numerals.

## Layout

The desktop container is capped at 1320px with 56px side gutters. At 1050px and below, gutters become 32px; at 760px and below, 20px. Above 1600px, the cap is 1400px with 80px gutters. Sections use broad vertical spacing and thin rules rather than repeated cards.

Desktop dispatch is source, route and arrival; graph and morning review pair a selectable region with detail. Below 760px, these regions stack, the play control precedes the route, and review choices become three columns above detail. Navigation retains its primary action; below 380px the preview badge disappears. Keep the primary action on one line.

## Elevation & Depth

No box shadows are used. Panel tones, one-pixel dividers and selected fills establish depth. Focus is an apricot 3px outline with 5px offset; on the chartreuse section the outline becomes dark ink.

## Shapes

Rounded rectangles are small controls and graph nodes; the larger radius belongs to the review container. Dispatch stations are circles, while paths and sunrise geometry are crisp SVG strokes. Keep diagrams flat and readable. Icons use SVG or CSS geometry.

## Components

- **Buttons:** compact chartreuse or dark fills, a 48px minimum desktop height and no wrapping. Hover brightness is 1.09 on buttons; text links underline. Preserve visible keyboard focus.
- **Navigation:** a Bricolage wordmark, separated text links and chartreuse primary action. The mobile header is 85px high.
- **Dispatch:** numbered selectable stations, explanatory copy and a user-started play/pause sequence. Path motion runs linearly over two seconds; reduced motion hides the travelling dash and disables smooth scrolling.
- **Knowledge graph:** bordered text nodes, chartreuse selection and highlighted connecting paths. Node type follows the detail heading. The file input opens local JSON; it is not an upload form.
- **Morning review:** selected rows gain the panel tone. Ready, blocked and proposed examples retain their labels and evidence notes.
- **Disclosure:** native details/summary controls preserve keyboard operation; expansion reveals ordinary body copy.

## Do's and Don'ts

### Do:
- Do label sample runs and sample evidence explicitly.
- Do preserve visible focus and reduced-motion behavior.
- Do place node type below the node heading.
- Do use routes and connections to explain actual relationships.

### Don't:
- Don't present the browser example as a running agent or a measured result.
- Don't replace SVG or CSS icons with decorative text glyphs.
- Don't turn every section into a rounded card.
