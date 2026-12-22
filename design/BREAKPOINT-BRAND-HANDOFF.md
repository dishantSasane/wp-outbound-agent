# TheBreakPoint brand handoff

This document records the locally approved site revision and the exact design values present in its source. It separates reusable brand primitives from marketing-site treatments. Values described as component-specific are examples from the current site, not a universal design token scale.

## Revision used

- Branch: `redesign/enterprise-studio`
- Commit: `51b1ba06a3e1c09c9492104070e47f18cde49638` — `Redesign site as premium AI engineering studio`
- This handoff was prepared from that checked-out revision. The untracked PDF and HTML brand guide are separate documentation artifacts and are not part of the referenced commit.

## Core brand tokens

### Color tokens

The utility palette in [`tailwind.config.js`](../tailwind.config.js) is the named core palette. The global dark page foundation and line colors are defined in [`src/index.css`](../src/index.css).

| Token | Exact value | Source / intended use |
|---|---|---|
| `ink-950` | `#04070d` | Deep page canvas, scrollbar track, dark mode foundation. `src/index.css`; `tailwind.config.js` |
| `ink-900` | `#070a12` | Dark surface tier. `tailwind.config.js` |
| `ink-850` | `#0a0e17` | Elevated dark surface tier. `tailwind.config.js` |
| `ink-800` | `#10131c` | Dark panel tier. `tailwind.config.js` |
| `ink-700` | `#171b26` | Scrollbar thumb and dark border/surface tier. `src/index.css`; `tailwind.config.js` |
| `mist-50` | `#eef3f9` | Bright text on dark backgrounds. `tailwind.config.js` |
| `mist-100` | `#d5dbe6` | Default body text on dark backgrounds; also `body` color in `src/index.css`. |
| `mist-300` | `#b8c7d9` | Secondary cool light text. `tailwind.config.js` |
| `mist-500` | `#8595ab` | Muted copy and metadata. `tailwind.config.js` |
| `mist-700` | `#5a6779` | Lowest contrast tier for quiet secondary details. `tailwind.config.js` |
| `ice-200` | `#d3ecff` | Light blue accent tint. `tailwind.config.js` |
| `ice-300` | `#a6daff` | Primary dark-theme highlight/action accent. `tailwind.config.js`; selection and surface highlight in `src/index.css`. |
| `ice-400` | `#7cc5f7` | Mid blue accent. `tailwind.config.js` |
| `ice-500` | `#4ea6e6` | Deeper blue accent. `tailwind.config.js` |
| `--line` | `rgba(216, 231, 242, 0.10)` | Quiet dark-theme separators. `src/index.css :root` |
| `--line-strong` | `rgba(216, 231, 242, 0.18)` | Stronger dark-theme separators. `src/index.css :root` |

The source contains multiple related but distinct blue values. Preserve the named tokens above in utility-driven dark surfaces; marketing pages override color variables as documented below. Do not round or merge near matches such as `#1949ae` and `#1949ad`.

### Fonts and weights

Runtime font imports are in [`src/App.tsx`](../src/App.tsx). Marketing-site roles and several exact weights are in [`src/Studio.css`](../src/Studio.css), [`src/pages/Home.css`](../src/pages/Home.css), and [`src/components/ProjectEnquiry.css`](../src/components/ProjectEnquiry.css).

| Family | Shipped use | Weight evidence |
|---|---|---|
| Instrument Sans Variable | Main marketing UI, navigation, body copy, buttons and wordmark. Home sets `--bp-display: 'Instrument Sans Variable'`; footer declares the same family. | Source uses 400, 500, 550, 600, 620 and 650 in specific selectors. The variable family is imported from `@fontsource-variable/instrument-sans`. |
| Newsreader Variable | Editorial/display serif, page headings, selected italic emphasis. `--serif` in `src/Studio.css`. | Source uses 400, 420, 460 and 480; also 500 on the homepage heading. Italic stylesheet is imported in `src/App.tsx`. |
| Maple Mono | Eyebrow labels, technical metadata and step labels. `--bp-mono` in `src/Studio.css`. | Only the 400 stylesheet is imported (`@fontsource/maple-mono/latin-400.css`). Observed label declarations use 400 or inherit. |

The Tailwind config still names Inter, Instrument Serif and JetBrains Mono for generic utility classes. Those are not the three fonts imported by the final marketing app entry point. Treat those config names as a legacy utility definition, not as the marketing typography specification. The `--bp-sans` variable referenced by the enquiry input rule is not defined in the checked-in CSS; the rendered fallback depends on surrounding styles/browser inheritance. This is a source inconsistency, not a handoff token.

## Marketing-site styles

### Color modes and local variables

These are marketing-site variables, not global core tokens.

| Selector / context | Variable | Exact value | Use |
|---|---|---|---|
| `.bp-site.studio` | `--ivory` | `#faf3e5` | Overall warm studio/footer ground. `src/Studio.css` |
| `.studio .bp-content` | `--bp-text` | `#0c2454` | Light page primary text. `src/Studio.css` |
| `.studio .bp-content` | `--bp-blue` | `#1949ae` | Light page links, kicker and actions. `src/Studio.css` |
| `.studio .bp-content` | `--bp-edge` | `#18315b38` | Light page hairline/border color with alpha. `src/Studio.css` |
| `.studio .bp-content` | `--bp-muted` | `#374f71` | Light page secondary copy. `src/Studio.css` |
| `.studio .bp-content` | `--bp-panel` | `#fff9` | Translucent light panel fill. `src/Studio.css` |
| `.bp-site.studio` / home | `--bp-bg` | `#102450` | Deep navy hero and selected dark sections. `src/pages/Home.css` |
| `.bp-site.studio` / home | `--bp-text` | `#f5f5f4` | Home dark section text. `src/pages/Home.css` |
| `.bp-site.studio` / home | `--bp-muted` | `#cedaf1` | Home dark section secondary copy. `src/pages/Home.css` |
| `.bp-site.studio` / home | `--bp-edge` | `#ffffff40` | Home dark section separators. `src/pages/Home.css` |
| `.bp-site.studio` / home | `--bp-blue` | `#adcbff` | Home dark section accent. `src/pages/Home.css` |
| `.studio-home .introduction`, `#how-we-work` | `--bp-blue` | `#bcd6ff` | Local override for the homepage hero/process sections. `src/Studio.css` |
| `.studio-home .introduction`, `#how-we-work` | `--bp-muted` | `#dae6fb` | Local secondary text override. `src/Studio.css` |
| `.studio-home .introduction`, `#how-we-work` | `--bp-edge` | `#fff4` | Local separator override. `src/Studio.css` |
| `.observatory` footer | `--bp-blue` | `#1949ad` | Footer accent. This differs by one hex digit from studio `#1949ae`. `src/components/Footer.css` |
| `.sza-window` | `--bp-blue` | `#4876de` | Sza chat-specific blue override. `src/components/SzaChat.css` |

Additional marketing background colors are literal CSS values rather than tokens: `#c7dcff`, `#eef4ff`, `#faf1e3`, `#e9effb`, `#163e98`, `#123680`, and `#1d458e` appear in `src/Studio.css` or `src/components/ProjectEnquiry.css`. Keep their existing local context; the source does not define them as a shared palette.

### Spacing and layout

There is no global spacing scale or spacing-token set in the checked-in CSS. The following are explicit component/layout values; keep them local unless a future system deliberately promotes them:

| Element | Values in source | Source |
|---|---|---|
| Main content width | `width: min(87%, 1400px)` | `src/Studio.css` `.studio .bp-wrap` |
| Header | `min-height: 84px`; brand gap `12px` | `src/pages/Home.css` |
| Home hero vertical padding | `clamp(56px, 6.5vw, 115px)` | `src/pages/Home.css` |
| Main studio content bottom padding | `clamp(64px, 8vw, 146px)` | `src/Studio.css` |
| Contact/enquiry section | Desktop vertical padding `clamp(64px, 8vw, 140px)`, grid gap `7%`; at `max-width: 800px`, one column, gap `34px`, padding `48px 82px` (block start/end) | `src/components/ProjectEnquiry.css` |
| Enquiry form | `gap: 24px`; top border padding `28px`; inputs `padding: 14px`, label/input gap `8px` | `src/components/ProjectEnquiry.css` |
| Footer | Desktop columns gap `36px`; block padding `clamp(50px, 6vw, 100px) 42px`; mobile (`max-width:680px`) gap `20px 12px`, padding `36px 20px` | `src/components/Footer.css` |
| Editorial page headings | Responsive margins and padding use `clamp()` rather than a shared scale | `src/PagePolish.css` |

The values above are not a complete spacing inventory. Many sections set their own margins, gaps and padding in `src/Studio.css`, `src/pages/Home.css`, and component styles.

### Radii

No single site-wide radius token is defined. Current marketing examples:

- Primary header button: `6px` (`src/pages/Home.css`, `.studio .bp-button`).
- Enquiry submit button: `6px` (`src/components/ProjectEnquiry.css`).
- Enquiry text inputs and textarea: `5px` (`src/components/ProjectEnquiry.css`).
- Contact icon buttons: `50%` (circular) (`src/components/ProjectEnquiry.css`).
- Studio page panels/features: explicitly `border-radius: 0` (`src/Studio.css`).
- Homepage stage controls: `50%`; cube fallback tiles: `8px` (`src/pages/Home.css`).
- Editorial service method kicker: `.55rem`; journal focus overlay inherits its card radius (`src/PagePolish.css`).

Other non-marketing/utility radii exist (for example `rounded-2xl` and `rounded-full` in Tailwind utilities). They do not establish a single marketing component radius.

### Borders and surfaces

- Core dark separators use `--line` at 10% and `--line-strong` at 18% (`src/index.css`).
- Light marketing hairlines generally use `--bp-edge: #18315b38` (`src/Studio.css`).
- Homepage dark section rules use `--bp-edge: #ffffff40` (`src/pages/Home.css`).
- Header buttons have no border; studio page panels/features use horizontal 1px borders and square corners (`src/Studio.css`).
- Enquiry fields use a 1px `#17376a55` border and translucent white fill `#ffffffb3` (`src/components/ProjectEnquiry.css`).
- Footer has a 1px top divider `#10245033` where its content meets the studio wrapper (`src/Studio.css`).
- The `.surface` utility uses a 1px border with `--line`; `.surface-hi` adds a 1px pale-blue highlight (`src/index.css`).

### Buttons and interaction

- Main marketing button: no border, `6px` radius, `13px 20px` padding, `20px` icon gap, weight `550`; default background is current `--bp-text`, hover background is current `--bp-blue` (`src/pages/Home.css`). On studio pages, `.bp-page .bp-button` is overridden to `#163e98` with white text and hover `#102450` (`src/Studio.css`).
- Enquiry submit button: minimum height `46px`, `14px 20px` padding, `6px` radius, white text on `#163e98`; hover `#102450`; disabled opacity `0.7` (`src/components/ProjectEnquiry.css`).
- Contact icon controls: `54px` square, circular, 1px `#1949ae55` border; hover/focus-visible changes background to `--bp-blue` and text to white (`src/components/ProjectEnquiry.css`).
- Header navigation uses color change and a 2px underline indicator; active underline shifts by 6px (`src/pages/Home.css`).
- Transitions for marketing controls are generally 180–220ms; active controls translate down 1px (`src/components/SiteMotion.css`).

### Forms and focus

- Enquiry labels use weight `550`. Inputs/textarea use full width, `14px` padding, `8px` top margin, `16px/1.5` type and `5px` radius (`src/components/ProjectEnquiry.css`).
- On focus, enquiry fields become white and their border changes to the current `--bp-blue`; the transition is 180ms (`src/components/SiteMotion.css`). The CSS uses `:focus`, not a shared `:focus-visible` token.
- The contact icon links support both hover and `:focus-visible` with the same blue fill (`src/components/ProjectEnquiry.css`).
- Journal card links get a `2px` `--bp-blue` outline with `-4px` offset on `:focus-visible` (`src/PagePolish.css`).
- Sza launcher uses a `2px #a9caff` outline with `3px` offset on `:focus-visible` (`src/components/SzaChat.css`).
- There is no consistent site-wide focus ring color/width/offset token. Some page sections suppress outline for programmatic focus (`src/Studio.css` `.guide:focus`; `src/pages/Home.css` `.studio-section:focus`). Do not infer a universal focus behavior from one component.

## Logo assets and usage

| Asset | Current usage | Notes |
|---|---|---|
| [`src/assets/logo.png`](../src/assets/logo.png) | Imported by `src/components/Navbar.tsx`, `src/components/Footer.tsx`, and `src/components/loopScene.ts`. | Source-of-truth BP mark. It is a 612×408 PNG. Navbar crops the central symbol in a 39×39 box using `width:309%`, `left:-106%`, `top:-53%`, then applies `brightness(0) invert(1)` for the light mark. Footer uses the same crop geometry and a blue filter. Cube scene loads this asset for tile marks. |
| [`public/LOGO.png`](../public/LOGO.png) | No reference found in the checked-in app source. | Present in public assets, but not used by the current navbar/footer/cube implementation. Confirm before treating it as a separate approved logo variant. |

Navbar uses the cropped icon alongside the literal wordmark `TheBreakPoint`. Footer intentionally uses only the cropped logo and does not render the name as footer copy (`src/components/Footer.tsx`). Preserve aspect ratio, use a single-color treatment, and do not stretch the source PNG.

## Items not defined as shared tokens

- A universal spacing scale, radius scale, border system, button size scale, and focus-ring token are not present.
- There is no single shared marketing body-font variable: the home sets `--bp-display`; `--bp-sans` referenced by enquiry inputs has no definition in source.
- The full set of per-page background gradient values is implementation styling, not a canonical token palette.
- The source does not define a separate logo clear-space/minimum-size specification or a vector logo asset.

When extending the brand, reuse the documented core colors and font roles, then choose deliberately whether to promote a repeated component value into a new shared token. Do not treat this handoff's component examples as already-approved global tokens.
