# KnapResume v1 — Experience Design Standard

This document designs how KnapResume should *feel*, then derives every color, font, size, page and position from that feeling. Each rule names the effect it has on the person using it. A choice with no stated effect does not belong in the product.

Scope: the web app of Build Plan Phase 8. The UI calls the API only and holds no scoring logic. Tokens live in one file (`apps/web/styles/tokens.css`, mirrored in the Tailwind config); no color or size appears anywhere else.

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

## 3. Color

### 3.1 The palette

| Role | Name | Hex | Effect on the person |
| --- | --- | --- | --- |
| Parent 1 | **Deep Ink** | `#1B2A41` | Dark blue-black reads as stable and serious [likely: blue is the most widely preferred hue and is associated with trust across many cultures]. Used on text and anchors, it gives structure without the harshness of pure black. |
| Parent 2 | **Sage Teal** | `#2F6F6A` | Muted blue-green sits between calm and growth. Low saturation keeps arousal low [likely: saturated, warm colors raise arousal]; it signals "progress and agreement" for selected, matched and healthy states. [assumption on the meaning] |
| Accent | **Aged Brass** | `#A67C37` | A warm, desaturated gold gives a note of craft and quiet value (the feel of a fountain pen or a library fixture). Used rarely so it reads as *earned*, not decorative. [assumption] |
| Ground | **Paper** | `#F7F4EE` | Warm off-white lowers glare against pure white and echoes real paper, which supports the sense of a document being crafted [solid for glare reduction; assumption for warmth]. |
| Surface | **Card** | `#FFFFFF` | Pure white is used only inside cards and the PDF preview, so the *work* is the brightest thing on screen and draws the eye. [likely: eyes go to highest luminance contrast] |
| Line | **Hairline** | `#DDD7CA` | Warm grey dividers separate without shouting. |
| Text | **Ink** `#1B2A41`, **Muted** `#5A6270` | Body text is the Ink color at 13.9:1 contrast on Paper, well above the 4.5:1 minimum [solid]. Muted is for helper text only (5.3:1). |

Tints: `ink-700 #34445E` (hover on ink), `teal-800 #245A56` (hover on teal), `teal-50 #E4EFED` (selected and matched backgrounds), `brass-100 #F3EAD6` (pinned background), `brass-700 #7A5A22` (the only brass allowed for text).

### 3.2 Proportions (the physical effect of balance)

- **70% Paper and white, 25% Ink and Teal, 5% Brass.** A mostly quiet field means the few colored items carry signal, and the eye is not tired by competing hues [solid: salience requires contrast against a quiet background].
- **Exactly one brass element per screen at most.** A single warm point gives the eye a place to rest and reads as "this matters" (the pin, the indexed mark, the active tab). Two or more turn into decoration and lose meaning.
- **Teal is for the person's agreement and progress** (selected, matched, covered). **Ink is for structure and the main action.** Never swap them, so the person learns the code without being taught.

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

| Token | Size / line | Weight | Effect |
| --- | --- | --- | --- |
| `display` | 32 / 40 | Serif 600 | One per page. Anchors where the person is; its size gives hierarchy without needing a loud color. |
| `h2` | 24 / 32 | Serif 600 | Section break; slows the eye at natural pauses. |
| `h3` | 18 / 28 | Inter 600 | Card titles; scannable. |
| `body` | 16 / 24 | Inter 400 | Default. 16 px with 1.5 line height is a comfortable reading size [solid]. |
| `body-sm` | 14 / 20 | Inter 400 | Tables and helper text. Lower prominence for secondary detail. |
| `label` | 14 / 20 | Inter 500 | Field labels and buttons; medium weight says "this is a handle, not content". |
| `caption` | 12 / 16 | Inter 500 | Badges only; never for anything the person must read to proceed. |

Rules and their effect:
- **Inputs are 16 px minimum.** Smaller sizes cause involuntary zoom on phones and a feeling of the page "jumping".
- **Line length 60–75 characters.** Beyond that, readers lose their place when returning to the next line [solid].
- **Sentence case, never ALL CAPS.** Capitals read as shouting and slow reading by removing word shapes [solid].
- **No italics for emphasis in UI**; italics are used only to show a quotation of the person's *original* wording, so italic always means "this is what you wrote".
- **Tabular figures in tables** so numbers line up and can be compared without effort.

---

## 5. Space, shape and depth

| Choice | Rule | Effect |
| --- | --- | --- |
| **Whitespace** | Spacing scale 4, 8, 12, 16, 24, 32, 48, 64 px only. Cards use 24 px padding; sections 48 px apart. | Generous space lowers perceived load and reads as calm and confident. Crowding reads as pressure. Grouping by proximity tells the brain which items belong together without lines [solid: Gestalt proximity]. |
| **Corner radius** | 8 px on inputs and buttons, 14 px on cards and modals. | Softly rounded corners read as friendly and safe; sharp corners read as hard and clinical. Large radii (pills) are reserved for badges so they look like labels, not buttons. |
| **Borders and shadows** | 1 px Hairline; one card shadow `0 1px 2px rgba(27,42,65,.06)`; one modal shadow. | Shadows are faint so the page feels *flat and stable*. A big shadow implies floating, which feels temporary and unsettled. |
| **Motion** | 150 ms ease-out on hover and focus; 250 ms for panels. Nothing loops, bounces or pulses. Honor `prefers-reduced-motion`. | Short, soft motion confirms an action and tells the eye what changed [solid]. Looping motion pulls attention away from the task and raises stress. |
| **Density** | Row height 48 px in tables; button height 40 px. | Targets are large enough to hit without precision (Fitts's law) [solid], so the hand never feels clumsy. |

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
+------------------------------------------------------------+
| Top bar 56px: name (left)                 Account (right)  |
+--------+---------------------------------------------------+
| Side   |  Page title (serif)                 [Primary]      |
| nav    |  one line of context                               |
| 208px  |  ------------------------------------------------ |
|        |  Content (max 1120px; form column 680px)           |
+--------+---------------------------------------------------+
```

| Element | Position | Effect |
| --- | --- | --- |
| **App name** | Top left, plain text in Ink on Paper | Top-left is where the eye lands first; a quiet wordmark says "calm, not a brand shouting". |
| **Top bar and side nav** | Ink background, white text | A dark frame makes the pale content area feel like a lit page inside it, drawing focus inward. |
| **Active nav item** | Left edge brass bar 3 px, Teal-50 fill | The single brass mark per screen (see §3.2); marks "you are here". |
| **Page title** | Top left of content | Orients before anything else. One per page. |
| **Primary action** | Top right of the content header, and again at the end of a long form | Right side is the natural "forward" direction; a single filled Ink button there is the only strong contrast on the page, so the next step is unmistakable. |
| **Secondary action** | Immediately left of the primary | Clear order of preference without extra words. |
| **Destructive action** | Isolated at the bottom of Account, never adjacent to the primary action | Distance prevents accidental clicks and the dread of "will I lose something?" |
| **Form flow** | Single column, label above field, help below, error below | One path down the page; no sideways eye movement; errors appear where the eye already is. |
| **Cancel / Save** | Bottom left, Save first | Reading order matches priority. |
| **Toasts** | Bottom right, 5 s; errors persist until dismissed | Peripheral, so they inform without interrupting; errors persist because a vanishing error creates doubt. |

### The Workspace (the screen that matters most)

```
+----------------------------------+-------------------------+
| Left 60%: the resume page,       | Right 40% (tabs):       |
| white, centred, true page ratio, | Bullets | Coverage | Gaps|
| soft shadow                      | Coverage bar (Teal)     |
|                                  | Bullet cards            |
+----------------------------------+-------------------------+
|     [Regenerate]                          [Download PDF]    |
+--------------------------------------------------------------+
```

- **The page is brightest and largest.** The person is looking at *their own document*; that is the emotional payoff of the product, so it gets the most pixels and the highest luminance.
- **Explanation sits on the right, beside the page and never over it.** The person can check a claim without losing sight of the result, which builds trust in the automation.
- **Coverage is a Teal bar with a number**, titled "Requirements covered", not "Score". It describes the job match and never grades the person.
- **Each bullet card** shows the rewritten line, an "Original" toggle (the original in italics), the requirement it matches (Teal-50 chip), the check badges, and Pin and Exclude buttons with text labels.
- **Pinned** bullets get a Brass-100 ground and a brass pin icon (the one brass element here); **excluded** bullets are muted and struck through. Both are reversible with one click, so the person feels in control.
- **"Changes pending"** is a quiet info banner until Regenerate is pressed, so the person knows nothing is lost and nothing is silently applied.
- **Download is the single filled Ink button**, bottom right: the finish line.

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

- Colors, fonts, spacing, pages and components change here first, then in `tokens.css`. A page that conflicts with this document is a bug.
- Stack: Next.js App Router, Tailwind with only the tokens above, Radix UI primitives for Modal, Tabs and Select, Lucide icons.
- A component is done when it has every state (default, hover, focus, active, disabled, loading, error), keyboard behavior, an axe pass, and uses tokens only.
