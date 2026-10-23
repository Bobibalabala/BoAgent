# glass-dashboard-components Specification

## Purpose
C 方案的 dashboard 级视觉组件规范——bento 统计网格、玻璃 Agent 卡片、鼠标跟随光晕、count-up 数字、状态呼吸点、入场动画的视觉与交互要求。参考实现：`frontend/demo/index-v2.html`。

## ADDED Requirements

### Requirement: Bento statistics grid
The system SHALL provide a bento-style statistics grid for the dashboard, supporting asymmetric card spans (wide = 2 columns, tall = 2 rows) with glass surfaces and top highlight lines.

#### Scenario: Grid layout rendering
- **WHEN** the dashboard page loads
- **THEN** system renders a CSS Grid with `grid-template-columns: repeat(4, 1fr)`, `grid-auto-rows: 128px`, and `gap: 16px`; cards with `.wide` span 2 columns, cards with `.tall` span 2 rows

#### Scenario: Stat card content
- **WHEN** a stat card is rendered
- **THEN** it displays a label (13px, `--fg-dim`), a large value (40px Space Grotesk, or 52px for tall cards), and an optional delta indicator (↑/↓ with teal/rose color)

#### Scenario: Conic progress ring
- **WHEN** a tall running-card stat includes a progress ring
- **THEN** system renders a circular element using `conic-gradient` with the primary teal color for the filled arc and `rgba(255,255,255,0.08)` for the remaining arc, with an inner cutout showing the percentage text

#### Scenario: Sparkline bar chart
- **WHEN** a tall running-card stat includes historical data
- **THEN** system renders a flex row of vertical bars with heights proportional to values, using a gradient fill from `--teal` to transparent

#### Scenario: Model distribution rows
- **WHEN** a wide model-card stat is rendered
- **THEN** it displays a list of model names with horizontal progress bars and percentage labels, each bar using a distinct gradient (teal→cyan, violet→teal, etc.)

### Requirement: Glass agent cards
The system SHALL render Agent list items as glassmorphic cards with top highlight lines, hover elevation, mouse-follow glow, and status badges.

#### Scenario: Card surface rendering
- **WHEN** an agent card is displayed
- **THEN** it uses `var(--glass)` background, `var(--glass-border)` 1px border, 20px border-radius, `backdrop-filter: blur(14px)`, and a `::before` pseudo-element top highlight line (white gradient, 22% opacity, inset 20% from left/right)

#### Scenario: Card hover interaction
- **WHEN** user hovers an agent card
- **THEN** border transitions to `var(--glass-border-hi)`, card lifts via `translateY(-5px)`, and a box-shadow appears: `0 20px 40px -20px rgba(0,0,0,0.6), 0 0 0 1px rgba(45,212,191,0.15)` (dark) or the light-theme equivalent

#### Scenario: Card content structure
- **WHEN** an agent card is rendered
- **THEN** it contains: icon container (44px, gradient background per category, lucide SVG 22px), title (15px semibold), subtitle/ID (12px JetBrains Mono, `--fg-faint`), description (13px, 2-line clamp), tag pills, and footer with timestamp + call count

#### Scenario: Tag pills
- **WHEN** tags are rendered on an agent card
- **THEN** each tag uses 11px font, 6px border-radius, `rgba(255,255,255,0.05)` background with 1px border; tool tags use cyan text/border, MCP tags use amber text/border

### Requirement: Status badges with breathing dot
The system SHALL display agent status as pill badges with an animated dot indicator for live/warn/idle states.

#### Scenario: Live status badge
- **WHEN** an agent has status "live" / "running"
- **THEN** badge renders with teal text on `rgba(45,212,191,0.12)` background, containing a 6px dot that pulses (opacity 1→0.5→1, scale 1→0.85→1, 1.8s ease-in-out infinite) and has a `box-shadow: 0 0 8px var(--teal)` glow (dark only; light theme removes glow)

#### Scenario: Idle status badge
- **WHEN** an agent has status "idle"
- **THEN** badge renders with `--fg-dim` text on `rgba(255,255,255,0.05)` background with a static `--fg-faint` dot

#### Scenario: Warning status badge
- **WHEN** an agent has status "warn" / "rate-limited"
- **THEN** badge renders with amber text on `rgba(251,191,36,0.12)` background with a static amber dot

### Requirement: Mouse-follow glow effect on cards
The system SHALL render a radial gradient glow inside stat cards and agent cards that follows the pointer position within each card's bounds.

#### Scenario: Pointer movement updates glow position
- **WHEN** pointer moves over a card
- **THEN** JavaScript updates `--mx` and `--my` CSS custom properties on the card element to the pointer's local coordinates, and a `::after` pseudo-element renders `radial-gradient(360px circle at var(--mx) var(--my), rgba(45,212,191,0.12), transparent 45%)` with opacity transitioning from 0 to 1

#### Scenario: Pointer leaves card
- **WHEN** pointer exits the card
- **THEN** the `::after` opacity transitions back to 0

### Requirement: Entrance animations
The system SHALL animate cards and stats into view using a fade-in-up animation triggered by IntersectionObserver.

#### Scenario: Element enters viewport
- **WHEN** a `[data-rise]` element intersects the viewport (threshold 0.1)
- **THEN** system adds class `.in` which triggers `@keyframes rise` (opacity 0→1, translateY 16-20px→0) with `cubic-bezier(0.2, 0.7, 0.2, 1)` timing over 0.55s

#### Scenario: Staggered delays
- **WHEN** multiple elements enter simultaneously
- **THEN** each element receives an incremental `animation-delay` (base 0.05s + index * 0.06-0.07s) creating a cascading entrance effect

#### Scenario: Reduced motion preference
- **WHEN** `prefers-reduced-motion: reduce` is active
- **THEN** all entrance animations are disabled and elements render immediately at their final position

### Requirement: Count-up number animation
The system SHALL animate numeric stat values from 0 to their target value using a cubic ease-out curve.

#### Scenario: Number animation on load
- **WHEN** the dashboard loads and elements with `[data-count]` are present
- **THEN** after a 250ms delay, each number animates from 0 to its target over 1100ms using `1 - Math.pow(1 - progress, 3)` easing, updating textContent with locale-formatted integers

### Requirement: Ghost and primary button styles
The system SHALL provide two C-scheme button variants: ghost (glass) and primary (glowing gradient).

#### Scenario: Ghost button rendering
- **WHEN** a button uses the ghost variant
- **THEN** it renders with `var(--glass)` background, `var(--glass-border)` 1px border, `backdrop-filter: blur(12px)`, 40px height, 12px border-radius; on hover, background transitions to `var(--glass-strong)` and border to `var(--glass-border-hi)`

#### Scenario: Primary button rendering
- **WHEN** a button uses the primary variant
- **THEN** it renders with `linear-gradient(135deg, var(--teal), var(--cyan))` background, dark text (`#04141a`), `box-shadow: 0 0 0 1px rgba(45,212,191,0.3), 0 8px 24px -8px rgba(45,212,191,0.6)`; on hover, lifts 1px and intensifies shadow

### Requirement: Collapsible sidebar with divider notch
The system SHALL provide a collapsible sidebar (248px expanded, 72px collapsed) where the right-edge divider line forms a continuous visual unit with the collapse button notch.

#### Scenario: Sidebar expanded state
- **WHEN** sidebar is in default state
- **THEN** width is 248px, nav items show icon + text label, brand shows mark + name, footer shows avatar + name + role

#### Scenario: Sidebar collapsed state
- **WHEN** user clicks the collapse button
- **THEN** width transitions to 72px over 0.25s `cubic-bezier(0.4, 0, 0.2, 1)`, text labels/brand-name/footer-info fade to opacity 0 and width 0, nav items center their icons, badges hide

#### Scenario: Tooltip on collapsed nav items
- **WHEN** sidebar is collapsed and user hovers a nav item
- **THEN** a tooltip appears at `left: calc(100% + 12px)` showing the nav label text, styled with `var(--bg-2)` background, `var(--glass-border)` border, 12px font, 8px border-radius, and a subtle slide-in animation

#### Scenario: Divider line with integrated notch
- **WHEN** sidebar renders its right edge
- **THEN** a 1px line is drawn via `::before` pseudo-element at `right: 0`, with a `clip-path: polygon()` gap (±28px from vertical center) forming the notch; the collapse button sits at `right: -10px` straddling this line, visually integrating with the notch as one continuous element

#### Scenario: Collapse button arrow direction
- **WHEN** sidebar is expanded
- **THEN** the DArrowLeft SVG icon points left («); when collapsed, the SVG rotates 180° to point right (»)

### Requirement: Page header with eyebrow and gradient title
The system SHALL render page headers with an eyebrow label (uppercase, teal dot indicator), a gradient title, and action buttons aligned right.

#### Scenario: Eyebrow rendering
- **WHEN** a page header is displayed
- **THEN** an eyebrow line renders above the title: 12px uppercase text with 0.16em letter-spacing in `--teal` color, preceded by a 6px pulsing dot (`box-shadow: 0 0 10px var(--teal)`, 2s pulse animation)

#### Scenario: Gradient title rendering
- **WHEN** the h1 title is displayed
- **THEN** it uses 38px Space Grotesk font-weight 700 with `background: linear-gradient(180deg, #fff 30%, #9aa3b8)` (dark) or `linear-gradient(180deg, #0f172a 30%, #64748b)` (light), clipped to text