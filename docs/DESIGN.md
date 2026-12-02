# KnapResume v2 — Editorial Studio Design Standard

This document defines how KnapResume should *feel*, then derives every surface, color, font, size, layout and component from that feeling. Each rule names the effect it has on the person using it. A choice with no stated effect does not belong in the product.

Scope: the web app in `apps/web/`. The UI calls the API only and holds no scoring or selection logic. All design tokens live in `apps/web/src/styles/tokens.css` and are consumed by `apps/web/src/styles.css`; no raw hex color or arbitrary spacing value appears in components.

**Evidence note.** Rules are tagged **[solid]** (well-replicated: legibility, working memory, motor targeting, contrast), **[likely]** (consistent findings, context-dependent) or **[assumption]** (a design bet, common in practice but weakly evidenced, e.g. what a specific hue "means"). Color-emotion links are culture- and context-dependent, so no color is allowed to carry meaning alone. Assumptions are checked in user testing before release (§11).

---

## 1. The person and their state

A job seeker, often mid-career-anxiety, entering the most personal facts they own: employers, dates, achievements, gaps. They are:

| State | What it does to behavior | What the product must do |
| --- | --- | --- |
| **Anxious and self-critical** | Reads neutral wording as judgment; abandons forms that feel like tests | Never grade the person. Grade the *match*. Say "this job asks for X; your record doesn't show it yet", never "you lack X". |
| **Short on attention** | Working memory holds about 4 items [solid]; every extra choice slows decisions | One decision per screen; at most 4 grouped items in view; the next step is always obvious. |
| **Distrustful of automation** | Fears the machine will invent or exaggerate | Show the original beside every rewrite; show why each bullet was chosen; the LLM never adds facts, and the UI says so. |
| **Handing over private data** | Hesitates at anything that looks like marketing or tracking | Plain, quiet, no ads, no popups, no third-party scripts; deletion is visible and honest. |
| **Working in long sessions** | Eye strain and fatigue erode accuracy | Low glare, generous spacing, no motion for its own sake. |

## 2. The intended feeling

Target: **a quiet study with a good lamp**. Not a dashboard, not a startup landing page, not a game.

| Feel | Meaning in practice |
| --- | --- |
| **Safe** | Predictable positions, nothing moves unasked, nothing is lost without confirmation. |
| **Respected** | Plain language, no cheerleading, no exclamation marks, no mascot. |
| **Capable** | The person feels more skilled after each step, because the screen shows their own record clearly. |
| **Unhurried** | Whitespace and calm pacing; progress is shown, never a countdown. |
| **Authoritative, not cold** | Serif headings give the weight of a printed document; warm neutrals avoid the clinical feel. |

Anti-goals (explicitly rejected): gamification, confetti, streaks, urgency colors, "AI sparkle" iconography, dense data-grids as the home screen, anything that implies the person is being scored.

---

## 3. Color and surface architecture

### 3.1 The palette

| Role | Name | Hex | Effect on the person |
| --- | --- | --- | --- |
| Parent 1 | **Deep Ink** | `#1B2A41` | Dark blue-black reads as stable and serious [likely: blue is the most widely preferred hue and is associated with trust across many cultures]. Used on text, primary actions, and the editorial rail (`#162235`), it gives structure without the harshness of pure black. |
| Parent 2 | **Sage Teal** | `#2F6F6A` | Muted blue-green sits between calm and growth. Low saturation keeps arousal low [likely: saturated, warm colors raise arousal]; it signals "progress and agreement" for selected, matched and healthy states. [assumption on the meaning] |
| Accent | **Aged Brass** | `#A67C37` | A warm, desaturated gold gives a note of craft and quiet value (the feel of a fountain pen or a library fixture). Used purposefully so it reads as *earned*, not decorative. [assumption] |
| Surface 1 | **Paper** | `#F5F2EB` | Warm off-white lowers glare against pure white and echoes real paper, supporting the sense of a document being crafted [solid for glare reduction; assumption for warmth]. |
| Surface 2 | **Paper Recessed** | `#EAE5DA` | A slightly deeper warm linen used for the drafting mat behind the resume preview, segmented control wells, and secondary inset bands — creating physical depth without heavy shadows. |
| Surface 3 | **Card Subtle** | `#FAF8F4` | Soft elevated tint for table headers, card footers, and quiet summary strips. |
| Surface 4 | **Card** | `#FFFFFF` | Pure white is reserved for primary content cards and the A4 resume sheet, so the *work* is the brightest thing on screen and draws the eye [likely: eyes go to highest luminance contrast]. |
| Line | **Hairline** | `#DDD7CA` | Warm grey dividers separate without shouting. Stronger interactive borders use `#C7BFAF`; subtle inner dividers use `#EAE5DC`. |
| Text | **Ink** `#1B2A41`, **Muted** `#5A6270` | Body text is Ink at 13.7:1 contrast on Paper, well above the 4.5:1 minimum [solid]. Muted is for helper and metadata text (5.2:1). |

Tints and dark-rail tokens:
- Dark rail: `rail #162235`, `rail-elevated #1E2E47`, `rail-line #263854`, `rail-muted #9AA8BD`.
- Interactive tints: `ink-700 #2A3D5A` (hover on ink), `teal-800 #245A56` (hover on teal), `teal-50 #E6F1EF` (matched/selected surfaces), `teal-100 #CFE4E0` (matched border), `brass-100 #F5ECD8` (pinned surface), `brass-200 #E3CFA4` (pinned border), `brass-700 #7A5A22` (the only brass allowed for text).

### 3.2 Proportions (the physical effect of balance)

- **70% Paper and white, 25% Ink and Teal, 5% Brass.** A mostly quiet field means the few colored items carry signal, and the eye is not tired by competing hues [solid: salience requires contrast against a quiet background].
- **Brass is reserved for craft and "you are here" markers** (brand emblem, active nav bar, active tab underline, indexed badge, pinned bullet). Keep it under 5% of the viewport so it never turns into decoration.
- **Teal is for the person's agreement and progress** (selected, matched, covered, profile steps completed). **Ink is for structure and the main action.** Never swap them, so the person learns the code without being taught.

### 3.3 Status colors (kept apart from the brand)

Status colors are the only place color means a warning. They are **not** the brand colors, so the brand never feels alarmed.

| State | Color | Wording style | Why |
| --- | --- | --- | --- |
| Success | `#2E6B4A` on `#E6F1EA` | "Checked: every figure matches your record." | Calm green on a soft ground; confirms without celebrating. |
| Caution | `#8A5A12` on `#FBF0DA` | "This requirement isn't covered yet." | Amber is read as "look here", not "you failed". Never used for the person's own data quality. |
| Error | `#9F2A22` on `#FBE9E7` | "We couldn't parse this. Paste it as plain text and try again." | A muted red avoids the panic response of saturated red [likely]. States what happened and the next move. |

Rules: every status has an icon and a text label (about 8% of men have a color-vision difference; color alone excludes them) [solid]. Never red text on the person's own content. Gaps are shown in amber as *information about the job*, never in red as a flaw in the person.

### 3.4 Hard rules

- Contrast: 4.5:1 for text, 3:1 for icons and borders [solid]. Brass is large-text or ornamental only; use `brass-700` for brass text.
- No gradients, no glow, no neon, no pure black. Gradients and glow add visual noise and a "marketing" feel that undermines trust.
- No dark mode in v1 (cost vs. benefit); revisit with user feedback.
- The generated PDF is black on white and ignores this palette (ATS-safe).

---

## 4. Typography

| Use | Face | Effect |
| --- | --- | --- |
| **Headings** | Source Serif 4, weight 600 | Serifs recall books and formal documents. This gives gravity and a human, authored quality, so the page title feels like the heading of *their* document, not an app panel. [likely] |
| **Body and controls** | Inter, 400 / 500 / 600 | A neutral, highly legible sans with large x-height keeps long reading and form entry fatigue-free [solid]. |
| **Figures, IDs** | JetBrains Mono, 400 | Monospace is reserved for machine things (IDs, raw JSON), signaling "this is system data, not your words." |

Self-host all fonts. A font CDN would reveal that this person is using a resume tool, a privacy leak.

### Scale (each size has a job)

| Token | Size / line | Weight / tracking | Effect |
| --- | --- | --- | --- |
| `display` | 32 / 40 | Serif 600, `-0.025em` | One per page. Tight editorial tracking gives authority and anchors where the person is without needing a loud color. |
| `h2` | 22 / 30 | Serif 600, `-0.015em` | Section break and modal titles; slows the eye at natural pauses. |
| `h3` | 17 / 24 | Inter 600, `-0.01em` | Card titles; crisp and scannable. |
| `body` | 15.5 / 24 | Inter 400 | Default. Comfortable reading size with generous line height [solid]. |
| `body-sm` | 14 / 20 | Inter 400 | Tables, card metadata, and helper text. Lower prominence for secondary detail. |
| `label` | 13.5 / 20 | Inter 500 | Field labels and buttons; medium weight says "this is a handle, not content". |
| `eyebrow` | 12.5 / 16 | Inter 500, `+0.02em` | Quiet section kicker above headings or sidebar nav groups (sentence case, never ALL CAPS). |
| `caption` | 12 / 16 | Inter 500 | Badges, counters and status pills; never for long prose. |

Rules and their effect:
- **Inputs are 16 px minimum.** Smaller sizes cause involuntary zoom on phones and a feeling of the page "jumping".
- **Line length 60–75 characters.** Beyond that, readers lose their place when returning to the next line [solid].
- **Sentence case, never ALL CAPS.** Capitals read as shouting and slow reading by removing word shapes [solid].
- **No italics for emphasis in UI**; italics (`font-style: italic`) are used only to show a quotation of the person's *original* wording, so italic always means "this is what you wrote".
- **Tabular figures (`font-variant-numeric: tabular-nums`)** on all weights, counts, dates and percentages so numbers align cleanly.

---

## 5. Space, shape and depth

| Choice | Rule | Effect |
| --- | --- | --- |
| **Whitespace** | Spacing scale 4, 8, 12, 16, 20, 24, 32, 48, 64 px only. Cards use 24 px padding; sections 32–48 px apart. | Generous space lowers perceived load and reads as calm and confident. Grouping by proximity tells the brain which items belong together without heavy boxes [solid: Gestalt proximity]. |
| **Corner radius** | 8 px on inputs, buttons and chips; 12–14 px on cards and panels; 16 px on modals and the drafting mat. | Softly rounded corners read as refined and approachable. Pill radii (`999px`) are reserved for status badges and filter pills so they look distinct from buttons. |
| **Borders and elevation** | 1 px Hairline borders plus a 4-step quiet elevation ladder: `shadow-xs` (buttons/inputs), `shadow-sm` (cards), `shadow-paper` (multi-layered realistic sheet shadow for the A4 resume preview), `shadow-modal` (dialogs). | Subtle layered elevation gives tactile realism to the document without flashy floating effects. |
| **Motion** | 150 ms ease-out on hover, border and focus transitions; 220 ms for panels and drawer open/close; subtle `translateY(1px)` press feedback on buttons. Nothing loops, bounces or pulses. Honor `prefers-reduced-motion`. | Crisp micro-feedback confirms every click and tells the eye what changed [solid]. |
| **Density** | Row height 48–52 px in tables; button height 40 px (36 px for compact card actions). | Targets are large enough to hit without precision (Fitts's law) [solid], so the hand never feels clumsy. |

---

## 6. Structure of the product (how many pages, and why)

Fewer pages means fewer decisions [solid: Hick's law, choice time grows with options]. Nine screens in total, in a deliberately linear journey.

| # | Route | Screen | The person's goal | Intended feeling |
| --- | --- | --- | --- | --- |
| 1 | `/sign-in` | Sign-in | Get in | Safe: one field, one button, a short sentence on what is stored. |
| 2 | `/` | Home | See where I am | Oriented: three things only (profile completeness, last job, "New job"). |
| 3 | `/profile` | Profile (tabs: Header, Education, Groups, Section items, Skills) | State who I am once | Unhurried: one tab at a time; progress is shown as "3 of 5 sections", never a score. |
| 4 | `/profile/facts` | Facts | Record what I did | Capable: each fact is a tidy card; adding one is the primary action. |
| 5 | `/jobs/new` | New job | Show the role | Simple: one big text area, one button. |
| 6 | `/jobs/[id]` | Requirements | See what the job asks | Informed: a clear table of what the job wants; no judgment of the person. |
| 7 | `/resumes/[id]` | Workspace | Review and shape my resume | In control: the document is the hero; every choice is reversible. |
| 8 | `/account` | Account | Export or delete my data | Respected: plain, honest, no dark patterns. |
| 9 | `/404`, `/error` | Not found, error | Recover | Reassured: says what happened, offers one way back. |

Journey: Sign in → Home → (profile, once) → New job → Requirements → Workspace → Download. After the first run the person only repeats steps 5–7, which keeps the repeat loop short.

---

## 7. Where things go (position is meaning)

Readers of left-to-right languages scan in an F-shape: the top and left are seen first [likely]. Positions are fixed so the person builds muscle memory and stops *looking* for things.

```
+----------------+---------------------------------------------------+
| Editorial Rail |  Eyebrow / route context                          |
| 248px          |  Page title (serif)                   [Primary]   |
|                |  one line of context                              |
| [Mark] Knap    |  ------------------------------------------------ |
|                |                                                   |
| Overview       |  Content canvas (Paper ground, max 1160px;        |
|  Home          |  focused form column 680px)                       |
|  New job       |                                                   |
|                |                                                   |
| Your record    |                                                   |
|  Profile       |                                                   |
|  Facts         |                                                   |
|                |                                                   |
| -------------- |                                                   |
| Account        |                                                   |
| Sign out       |                                                   |
+----------------+---------------------------------------------------+
```

| Element | Position | Effect |
| --- | --- | --- |
| **Editorial Rail** | Full-height left rail (248 px) in Deep Ink (`#162235`) | Frames the entire application like a bookbinding spine, leaving the warm Paper content canvas open and uncluttered. On viewports `< 960 px`, collapses into a clean top bar with a slide-over navigation drawer. |
| **Brand monogram + wordmark** | Top of the rail: geometric folded-page SVG emblem in Aged Brass & Paper beside the serif "KnapResume" wordmark and quiet subtitle "Fact-grounded resumes" | Gives craft and authorship without shouting. |
| **Grouped navigation** | Two quiet groups (`Overview` and `Your record`) with muted sentence-case labels; `Account` and `Sign out` anchored at the rail footer | Separates one-time record entry from the repeat job-tailoring loop; keeps account controls reachable without cluttering the header. |
| **Active nav item** | Left edge brass bar (3 px), elevated translucent teal surface, crisp white text | Unmistakable "you are here" anchor. |
| **Page header** | Eyebrow kicker (optional), Serif `h1`, one-line subtitle, right-aligned action cluster, hairline bottom rule | Orients the person immediately and cleanly separates context from workspace content. |
| **Primary action** | Top right of the page header, and again at the end of a long form | Right side is the natural "forward" direction; a single filled Ink button there is the strongest contrast on the page. |
| **Secondary action** | Immediately left of the primary | Clear order of preference without extra words. |
| **Destructive action** | Isolated in a distinct Danger Zone card at the bottom of Account, never adjacent to primary actions | Distance and subtle muted-red border framing prevent accidental clicks. |
| **Form flow** | Single column by default (`680 px` max), with compact paired fields (`grid-2`) on wide screens; label above field, help/error below | Keeps forms scannable and calm without excessive vertical scrolling. |
| **Cancel / Save** | Bottom left, Save first | Reading order matches priority. |
| **Toasts** | Bottom right, 5 s auto-dismiss for confirmations; errors persist until dismissed | Peripheral, so they inform without interrupting; persisting errors prevent doubt. |

### Screen-specific composition

- **Sign-in (`/sign-in`)**: Two-column editorial split on desktop. Left panel in Deep Ink with subtle architectural drafting-grid texture, brand emblem, serif statement ("Your record, shaped for each role"), and three quiet guarantees ("Stored facts only", "Deterministic selection", "Every figure verified"). Right panel: focused white card with a segmented Sign-in / Create-account switcher and plain privacy assurance.
- **Home (`/`)**: Two-column editorial grid at top — Left: **Your record** card with a segmented progress bar (`X of 5 sections started`) and clean interactive checklist rows (status pill + chevron, no raw blue link underlines); Right: **Tailor a resume** studio action card with direct "New job" CTA and three-step loop summary, paired with quiet count tiles (facts, roles/projects, jobs). Below: **Recent jobs** card with structured rows showing title, family/seniority badges, tabular date, and arrow affordance.
- **Profile (`/profile`)**: Underline tab bar with subtle completion dots on each tab (Header, Education, Groups, Section items, Skills), two-column paired form inputs where appropriate, structured item cards with metadata pills, and domain-specific empty-state icons.
- **Facts (`/profile/facts`)**: Compact summary strip (total facts, indexed count, roles/projects) plus interactive **role/project filter pills**. Each fact card displays its role badge, a Brass-outlined Indexed badge with check icon, clean canonical text, tool chips, and a subtle tinted footer with icon-labeled actions.
- **New job (`/jobs/new`)**: Two-column split (65% / 35%). Left: generous paste card with live character counter (`X / 20,000`) and readiness indicator. Right: quiet "What happens next" card naming the four deterministic stages.
- **Requirements (`/jobs/:id`)**: Header with family and seniority badges, requirement count pill, and primary "Build resume" action. While building, a 6-step visual progress tracker names each stage. Existing resume versions appear as clean cards with version badges and mini coverage meters. The requirements table pairs importance pills with proportional teal weight bars and right-aligned tabular figures.

### The Workspace (the screen that matters most)

```
+----------------------------------------------------------------------+
| Toolbar: Version N | Coverage pill | ATS pill  [Regenerate] [PDF]    |
+----------------------------------------------------------------------+
| (Optional) Pending changes banner: X pinned, Y left out     [Reset]  |
+-------------------------------------+--------------------------------+
| Left 58% — Drafting Mat             | Right 42% — Inspector Panel    |
| Recessed warm linen frame           | Tabs: Bullets | Coverage | Gaps|
| +---------------------------------+ |                                |
| | A4 Preview · Black on white     | | Bullet cards:                  |
| | [Elevated white A4 resume page] | |  - Pinned: Brass-100 tint      |
| |                                 | |  - Excluded: muted + struck    |
| |                                 | |  - Matched req chip (Teal-50)  |
| |                                 | |  - V1–V4 check pills           |
| |                                 | |  - Italic original toggle      |
| +---------------------------------+ |  - Keep / Leave out actions    |
+-------------------------------------+--------------------------------+
```

- **The Drafting Mat makes the document the hero.** The pure white A4 resume sheet rests inside a recessed warm linen frame (`--paper-recessed`) with a realistic layered shadow (`--shadow-paper`) and a quiet strip noting "A4 preview · Black on white, ATS-safe".
- **Explanation sits on the right, beside the page and never over it.** The person can inspect any line's provenance without losing sight of the rendered document.
- **Coverage is a Teal bar with tabular figures**, titled "Requirements covered", never "Score".
- **Each bullet card** displays the bullet text, its matched requirement chip (Teal-50), compact V1–V4 check pills, an expandable "Why this line" provenance block (with the original wording in italics), and labeled `Keep this fact` / `Leave out` controls.
- **Pinned** bullets receive a Brass-100 (`#F5ECD8`) ground, a 3 px brass left border, and a brass `Pinned` badge; **excluded** bullets dim and strike through with a `Left out` badge. Both are reversible in one click.
- **"Changes pending"** appears as a quiet inline banner whenever pins or excludes are active, offering `Reset` alongside `Regenerate`.
- **Download PDF is the single filled Ink button**, top right of the workspace toolbar: the finish line.

---

## 8. Components (each one's physical effect)

Components are built once in `apps/web/components/ui`; pages compose them and never restyle them.

| Component | Design | Effect on the person |
| --- | --- | --- |
| **Primary button** | Ink fill, white label, 40 px, 8 px radius | The strongest contrast on the page: unmistakable next step; the weight communicates commitment. |
| **Secondary button** | Teal outline | Visibly an option, not the main road. |
| **Ghost button** | Text only | Lowest visual cost for rarely used actions, so they do not compete. |
| **Danger button** | Muted red fill; only inside a confirm dialog | Red appears only at the point of real risk, so it keeps its meaning. |
| **Input** | 40 px, Hairline border, white fill, 2 px Teal focus ring with 2 px offset | The ring clearly says "you are here" for keyboard and screen users and gives a satisfying sense of precision. |
| **Label** | Always visible above the field | Placeholders vanish while typing and tax memory; permanent labels remove that load [solid]. |
| **Chip** (tool, skill) | 24 px, Hairline border, removable with a labeled "×" | Turns a list into tangible items the person can add and remove like tokens: low effort, high sense of control. |
| **Indexed badge** | Brass outline with a check | The one place brass signals "your fact is understood and ready"; a quiet reward. |
| **Check badges (V1–V4)** | Success or Caution with icon and words | Every claim is accompanied by proof; this answers "did the machine make something up?" |
| **Card** | White, Hairline, 14 px radius, 24 px padding | Groups related content so the brain handles one unit at a time. |
| **Table** | 48 px rows, sticky header, numbers right-aligned, weight bar beside the number | Comparison is easy; the bar gives instant magnitude while the number gives precision. |
| **Tabs** | Underline style, active tab Ink text with 2 px brass underline | Lets a big area be tackled in small pieces, and the underline is the single brass "you are here". |
| **Coverage bar** | Teal on Teal-50, number always shown | A concrete sense of progress that does not depend on color alone. |
| **Modal** | Centered, 14 px radius, dimmed ground, focus trapped, Esc closes | Pauses the world for one decision; the dimmed ground reduces competing stimuli. Delete-account requires typing `DELETE`: deliberate friction for an irreversible action. |
| **Toast** | Bottom right, status colors with icon | Confirms without interrupting. |
| **Empty state** | Small line icon, one sentence, one action | Turns "nothing here" from a dead end into an invitation; never blames. |
| **Skeleton** | Pale grey placeholder shapes, no shimmer | Preserves layout so nothing jumps; perceived wait feels shorter than a spinner [likely]. No shimmer, to keep stress low. |
| **Banner** | Inline, top of content, status colors | Persistent, readable context, never a popup. |
| **Icons** | Lucide, 20 px, 1.5 px stroke, always with a text label where actions are concerned | Thin, even lines match the serif's refinement; text labels prevent guessing. |

---

## 9. Language and tone

Words are part of the interface. Rules and their effect:

- **Second person, plain, short.** "Add what you did." Not "Leverage your accomplishments!" Hype words feel like a salesperson and break trust.
- **No grades on people.** Say "Requirements covered: 8 of 12", never "Resume strength: 67%". A grade triggers self-evaluation and anxiety.
- **Gaps are about the job.** "This role asks for Kubernetes; nothing in your record mentions it." Then offer: "Add a fact if you have used it."
- **Errors name the cause and the next step**, never the person: "We couldn't read that file", not "You uploaded an invalid file."
- **Progress, not wait.** Show the steps in order: Reading the job, Matching your facts, Choosing what fits, Rewording, Checking, Building the page. Naming the steps makes waiting feel purposeful and shows the machine is not guessing.
- **Honesty line, shown once in the workspace:** "Nothing here is invented. Every line comes from your record." This directly answers the distrust of automation.
- **No exclamation marks, emoji or "AI magic" wording.**

---

## 10. Trust, privacy and accessibility (the body, not the brand)

- **No third-party scripts, analytics or fonts.** Candidate text never goes into URLs (IDs only) or logs.
- **Data export and delete are first-class and honest**: the delete dialog lists exactly what is removed.
- **WCAG 2.2 AA**: full keyboard operation with visible focus; target size at least 24 px (aim 40); status never by color alone; one `h1` per page; form errors linked with `aria-describedby`; the PDF preview has a text alternative and a Download fallback.
- **Reduced motion honored.** Zoom to 200% without loss of function.
- Accessibility gate (Phase 8.7): 0 serious or critical `axe` violations on all nine screens.

---

## 11. Validation: proving it feels right

The feelings in §2 are hypotheses. Before release, test them rather than trust them.

| Test | Method | Pass when |
| --- | --- | --- |
| First-run comprehension | 5 users, think-aloud, no coaching | All reach a downloaded PDF; none ask "what do I do next?" at screens 5–7. |
| Trust | After the workspace, ask "Did the tool add anything that isn't true about you?" and "How sure are you?" | At least 4 of 5 say no and can show where each line came from. |
| Calm | Short post-task questionnaire (1–5): "calm / rushed", "respected / judged" | Median at least 4 on both. |
| Anxiety around gaps | Show a gap, ask how it felt | No one reads it as a verdict on themselves. |
| Legibility | Axe plus a contrast check on every token pair | 0 serious findings. |
| Palette assumptions | A/B the brass accent on and off with 5 users | If brass adds no clarity, remove it. |

Results go to the project decision log. A rule that fails its test is changed in this document first.

## 12. Change control and implementation

- Colors, fonts, spacing, pages and components change here first, then in `apps/web/src/styles/tokens.css` and `apps/web/src/styles.css`. A page that conflicts with this document is a bug.
- Stack: React 18 + Vite + TypeScript, Tailwind CSS v4 (`@theme` tokens in `apps/web/src/styles/tokens.css`), Radix UI Dialog (`@radix-ui/react-dialog`), Sonner (`sonner`), self-hosted `@fontsource` fonts, Lucide icons. No external CDNs, trackers or third-party font hosts.
- A component is done when it has every state (default, hover, focus, active, disabled, loading, error), keyboard behavior, an axe pass, and uses tokens only.
