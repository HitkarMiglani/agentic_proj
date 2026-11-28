# DESIGN.md — KnapResume v1 UX and design system

Derived from DIRECTION.md and SPEC.md. Owner: design agent. Applies to apps/web only; the PDF template layout is fixed by C-10 and the Plan's resume.typ.

## 1. Design intent

The candidate (U-1) enters many small, precise facts once (S-1, S-2) and later returns per job application to paste a JD and judge a generated page in a few minutes (S-3, S-4). The interface must make structured entry quick to repeat and make the reason behind every selected or missing bullet visible next to the page preview. Truthfulness (G-3) is shown, not claimed: the stored fact and validator results sit beside every rewrite.

## 2. Principles

1. Evidence beside output. Every generated bullet is displayed next to the stored fact it came from, because G-3 ranks first and the candidate is the final check.
2. Fields over free text. Data entry uses one field per fact attribute (verb, what, how, tools, metric), because R-2 and validators V1–V3 depend on structure.
3. Gaps are information, not errors. Uncovered requirements use neutral styling with the reason label, because R-9 distinguishes "no stored fact covers this" from "dropped for space" and red would push candidates to invent facts.
4. One primary action per screen. Each screen has a single filled button (Save fact, Generate resume, Regenerate, Download), because S-3 and S-4 are repeated per application.
5. Density in the workspace, space in entry forms. The workspace shows preview, coverage and explanations at once on ≥ 1280 px; forms use a single column, because comparison needs everything visible and entry needs focus.

## 3. Flows

Every screen lists empty, loading, error and permission-denied states. Permission-denied for all signed-in screens: redirect to sign-in with message "Sign in to continue." (R-1 AC3); a resource owned by someone else shows "Not found." (R-1 AC2).

| Screen | Traces | Content | Empty | Loading | Error |
| --- | --- | --- | --- | --- | --- |
| SC-1 Sign in | R-1 | Sign-in options per OQ-2 | n/a | Button spinner "Signing in…" | "Sign-in failed. Try again." |
| SC-2 Profile overview | R-2 | Header, education, groups with fact counts, skills, section items; "not yet indexed" badges | "Add your first project or role to start." + Add group | Skeleton rows (3) | "Could not load your profile. Reload." |
| SC-3 Fact form | R-2, R-3 | Fields: action verb, what, how, tools (chips), metric value + unit + text; proposed skill tags to confirm; unresolved terms list | Fields blank with examples from a real fact: "built", "payment reconciliation service" | Save button disabled + "Saving…" | Field errors inline, e.g. "Action verb is required." |
| SC-4 Duplicates | R-4 | Pairs with cosine ≥ 0.92 side by side; actions Keep both, Delete one | "No near-duplicate facts." | Skeleton | "Could not check duplicates." |
| SC-5 New job | R-5, R-6 | JD text area; after parse: title, family, seniority, requirement table (text, kind, must/nice, mentions, weight %) | "Paste a job description to start." | "Reading job description…" (up to 30 s) | "Could not read this job description. Try again." / "No requirements found in this job description." |
| SC-6 Resume workspace | R-8, R-9, R-12–R-17 | Left: PDF preview. Right: coverage %, gap list with labels, bullets with covered requirements, signal, original vs rewrite, V1–V4 badges, Pin/Exclude; Regenerate | n/a (only reached after generation) | Phase progress: Scoring → Selecting → Rewriting → Rendering | "Pinned bullets do not fit on one page; unpin 3 lines." / "Could not create the PDF." |
| SC-7 Download | R-18 | Download button issues expiring link | n/a | "Preparing download…" | "Download not available, try again." |
| SC-8 Account | R-19 | Export data, Delete account (typed confirmation "DELETE") | n/a | "Preparing export…" / "Deletion in progress" | "Export failed. Try again." |

Screens for U-2 evaluators (labelling, blind comparison) are not in apps/web; they run as eval/ tooling (R-21). ASSUMPTION.

## 4. Design tokens

Single source: `apps/web/tokens.ts`, mapped into `tailwind.config.ts`. Contrast measured against white #FFFFFF and surface #F6F8FA.

| Token | Value | Contrast on white / surface | Use |
| --- | --- | --- | --- |
| color.bg | #FFFFFF | n/a | Page, inputs |
| color.surface | #F6F8FA | n/a | Panels, table stripes |
| color.text | #1F2328 | 15.80 / 14.84 | Body text |
| color.text-muted | #57606A | 6.39 / 6.00 | Secondary text, labels |
| color.accent | #1D4ED8 | 6.70 / 6.30 | Primary buttons (white text 6.70), links, focus ring |
| color.success | #1A7F37 | 5.08 / 4.77 | Validator pass, covered requirement |
| color.danger | #CF222E | 5.36 / 5.03 | Validator fail, destructive actions |
| color.warning | #9A6700 | 4.87 / 4.57 | "Original wording" fallback badge, "not yet indexed" |
| color.border | #D0D7DE | 1.45 / 1.36 | Decorative dividers only |
| color.border-input | #8C959F | 3.04 / 2.85 | Input and checkbox borders; use only on color.bg (fails 3:1 on surface) |

Gaps use color.text-muted with an outline icon, not danger (principle 3).

| Scale | Values |
| --- | --- |
| Type (px / line-height) | 12/16 caption, 14/20 body-sm, 16/24 body, 20/28 h3, 24/32 h2, 30/36 h1; font Inter, fallback system-ui |
| Weight | 400 body, 600 headings and labels |
| Spacing (px) | 4, 8, 12, 16, 24, 32, 48 |
| Radius (px) | 4 inputs and badges, 8 panels |
| Elevation | 0 default; 1 = 0 1px 3px rgba(31,35,40,0.12) for popovers only |
| Motion (ms) | 120 hover/focus, 200 panel open; none under prefers-reduced-motion |
| Breakpoints (px) | 375 mobile entry, 768 tablet, 1280 workspace two-column |

## 5. Components

| Component | Purpose | Variants / states | Key props | Do not use for | Screens |
| --- | --- | --- | --- | --- | --- |
| Button | Trigger one action | primary, secondary, destructive; default, hover, focus, disabled, loading | `variant`, `loading`, `onClick` | Navigation (use Link) | all |
| TextField | Single-line input with label and error | default, focus, error, disabled | `label`, `error`, `hint` | Long JD text (use TextArea) | SC-3, SC-8 |
| TextArea | Multi-line input | default, focus, error | `label`, `rows` | Short fields | SC-5 |
| ChipInput | Tools and tags as chips | default, focus, error | `values`, `suggestions` | Free sentences | SC-3 |
| Badge | Short status | success (pass, covered), danger (fail), warning (original wording, not indexed), neutral (signal: tag/keyword/meaning) | `tone`, `label` | Interactive actions | SC-2, SC-3, SC-6 |
| DataTable | Rows of structured items | default, empty, loading | `columns`, `rows`, `empty` | Single records | SC-2, SC-4, SC-5 |
| BulletCard | Selected bullet with evidence | default, pinned, excluded | `rewrite`, `original`, `covered`, `signal`, `validators` | Profile list (no evidence there) | SC-6 (and regenerated views) |
| GapList | Uncovered requirements with labels | default, empty ("All requirements covered.") | `gaps` | Errors | SC-6 |
| Alert | Screen-level error or notice | error, info | `tone`, `message`, `action` | Field errors | all |

BulletCard is used by SC-6 only; kept as a component because the workspace and regenerated results share it and it carries the explanation contract (R-15). ASSUMPTION; drop if no second use appears.

## 6. Content rules

- Voice: plain, second person in UI ("your facts"), no exclamation marks.
- Capitalisation: sentence case for labels, buttons and headings.
- Error formula: what failed + what to do. "Could not read this job description. Try again."
- Empty-state formula: what is missing + first action. "Paste a job description to start."
- Gap labels exactly: "No stored fact covers this" and "Dropped for space".
- Terms from the DIRECTION Glossary: say "fact" in entry screens and "bullet" in the workspace; "must-have" and "nice-to-have"; never "AI-written".
- Numbers: coverage with one decimal and %, e.g. "Coverage 75.0%".

## 7. Accessibility (target WCAG 2.2 AA, A-5)

- Keyboard: every action reachable by Tab; Pin/Exclude toggles with Space; Regenerate and Generate with Enter.
- Focus order: follows visual order; workspace order is coverage → gaps → bullets → preview.
- Focus indicator: 2 px color.accent outline, 2 px offset (contrast 6.70).
- Screen reader: Badges include text, not colour only ("V1 numbers: pass"); PDF preview has a text alternative listing the bullets; phase progress uses aria-live="polite".
- Target size ≥ 24 × 24 px (WCAG 2.5.8).
- Reduced motion: all transitions 0 ms.
- Forms: each input has a visible label; errors linked with aria-describedby.

## 8. UI definition of done

A reviewer verifies from code and screenshots at 375, 768 and 1280 px:

- [ ] Screen traces to an R- in §3.
- [ ] No raw hex, px or ms values in components; only tokens (lint: stylelint/eslint rule banning hex literals outside tokens.ts).
- [ ] Empty, loading, error and permission-denied states present and screenshotted.
- [ ] Copy matches §6 formulas; no placeholder or lorem text.
- [ ] axe-core scan: 0 serious or critical violations.
- [ ] Keyboard-only walkthrough of the screen's primary action recorded in Playwright.
- [ ] Colour is never the only signal (badges carry text).
- [ ] Layout has no horizontal scroll at 375 px (entry screens) and shows two columns at 1280 px (SC-6).

## Self-Check

| Rubric item | Result | Evidence |
| --- | --- | --- |
| Each principle has a reason | Pass | Principles 1–5 each state "because" |
| Each flow has all states | Pass | §3 table columns plus shared permission-denied rule |
| Every token has an exact value | Pass | §4 tables; contrast ratios computed |
| UI checklist verifiable without opinion | Pass | §8 items are tool results or presence checks |
| Every screen traces to R- | Pass | Traces column SC-1 to SC-8 |
| Components used by ≥ 2 screens | Fail (minor) | BulletCard used only by SC-6; labelled ASSUMPTION |
