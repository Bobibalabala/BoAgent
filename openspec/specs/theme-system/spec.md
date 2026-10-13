# theme-system Specification

## Purpose
TBD - created by archiving change frontend-foundation. Update Purpose after archive.
## Requirements
### Requirement: Purple primary color scheme
The theme system SHALL use a teal color scheme as the primary brand color with hex value `#2dd4bf` (dark) / `#0d9488` (light), replacing the previous purple.

#### Scenario: Primary color applied to interactive elements
- **WHEN** user views buttons, links, or active states
- **THEN** system displays them using the teal primary color (`--teal`)

#### Scenario: Color variations for states
- **WHEN** user hovers or activates interactive elements
- **THEN** system applies appropriate lighter or darker variations of the teal color

#### Scenario: Gradient accents
- **WHEN** rendering primary buttons or brand marks
- **THEN** system uses a gradient from teal `#2dd4bf` to cyan `#22d3ee` (dark) or `#0d9488` to `#0891b2` (light)

### Requirement: Dark and light theme support
The theme system SHALL support both dark and light color modes with complete color palettes for each. Dark mode uses glassmorphism on deep backgrounds; light mode uses frosted white glass on cool gray backgrounds with real drop shadows instead of glows.

#### Scenario: Dark theme display
- **WHEN** dark theme is active
- **THEN** system uses background `#06080d`, foreground `#e9eef5`, glass panels at `rgba(255,255,255,0.035)` with `backdrop-filter: blur(14px)`, and glowing aurora blobs at opacity 0.55

#### Scenario: Light theme display
- **WHEN** light theme is active
- **THEN** system uses background `#f2f5fa`, foreground `#0f172a`, glass panels at `rgba(255,255,255,0.65)` with `backdrop-filter: blur(14px)`, real drop shadows instead of glows, aurora blobs at opacity 0.22, and teal text pressed to `#0d9488` for contrast ≥ 4.5:1

#### Scenario: Component adaptation
- **WHEN** theme switches between dark and light
- **THEN** all components automatically adapt their colors using CSS variables without layout shift

#### Scenario: Light theme glass logic
- **WHEN** light theme renders glass cards over aurora blobs
- **THEN** the frosted white glass (`rgba(255,255,255,0.65)` + blur) sits above the pastel blobs so the blur creates a visible frosted effect, unlike plain white which would hide the blobs entirely

### Requirement: Theme toggle control
The system SHALL provide a theme toggle control allowing users to switch between dark and light modes.

#### Scenario: Theme switch
- **WHEN** user clicks the theme toggle button
- **THEN** system immediately switches to the opposite theme and persists the preference

#### Scenario: Toggle button visibility
- **WHEN** user views the application interface
- **THEN** system displays the theme toggle button in the top navigation bar

#### Scenario: Theme persistence
- **WHEN** user returns to the application after closing
- **THEN** system restores the previously selected theme

### Requirement: Professional tool styling
The theme system SHALL apply C-scheme visual parameters including large border radii (20px cards, 14px small elements, 999px badges), glassmorphic surfaces, and multi-font typography.

#### Scenario: Border radius consistency
- **WHEN** rendering cards, stat panels, and agent cards
- **THEN** system applies 20px border radius; small elements (tags, nav items) use 14px; badges/pills use 999px

#### Scenario: Typography rendering
- **WHEN** displaying headings
- **THEN** system uses Space Grotesk font family with letter-spacing -0.02em

#### Scenario: Body text rendering
- **WHEN** displaying body text, labels, and UI copy
- **THEN** system uses Inter font family with 14-15px base size

#### Scenario: Monospace rendering
- **WHEN** displaying code, IDs, or numeric data
- **THEN** system uses JetBrains Mono font family

### Requirement: CSS custom properties
The theme system SHALL define all theme values as CSS custom properties (CSS variables) for dynamic theme switching, including new glass, aurora, glow, and noise tokens.

#### Scenario: Variable definition
- **WHEN** theme is loaded
- **THEN** system defines all color, spacing, typography, glass (`--glass`, `--glass-strong`, `--glass-border`, `--glass-border-hi`), aurora (`--blob-opacity`, `--noise-opacity`, `--grid-line`), shadow (`--card-shadow`), and mouse-glow (`--mx`, `--my`) values as CSS variables on the root element

#### Scenario: Component usage
- **WHEN** components reference theme values
- **THEN** components use CSS variables instead of hardcoded values

#### Scenario: Dual-theme variable sets
- **WHEN** switching themes
- **THEN** the `.dark` class on `<body>` or `data-theme="dark"` attribute swaps the entire variable set atomically

### Requirement: Aurora background layer
The theme system SHALL provide a fixed-position decorative background layer consisting of a subtle grid pattern, three drifting aurora blobs (teal, violet, cyan), and an SVG noise overlay.

#### Scenario: Background rendering
- **WHEN** any page loads
- **THEN** system renders a fixed `z-index: 0` background layer behind all content with grid lines, three animated radial-gradient blobs, and a fractalNoise SVG overlay

#### Scenario: Reduced motion
- **WHEN** user has `prefers-reduced-motion: reduce` enabled
- **THEN** aurora blob drift animations are disabled and blobs remain static

#### Scenario: Performance degradation
- **WHEN** device cannot maintain 60fps with backdrop-filter + multiple blobs
- **THEN** system provides a fallback that reduces blur radius and blob count (documented in design.md)

### Requirement: Glass surface tokens
The theme system SHALL define glassmorphic surface tokens for panels, cards, and sidebar, including background transparency, border luminance, and hover elevation.

#### Scenario: Glass card rendering
- **WHEN** a card component uses `var(--glass)` background
- **THEN** it renders with semi-transparent fill, `backdrop-filter: blur(14px)`, 1px `var(--glass-border)` border, and a top highlight line via `::before` pseudo-element

#### Scenario: Glass hover state
- **WHEN** user hovers a glass card
- **THEN** border transitions to `var(--glass-border-hi)`, card lifts with translateY(-3px to -5px), and mouse-follow glow appears via `--mx`/`--my` CSS variables

### Requirement: Mouse-follow glow effect
The theme system SHALL support a per-card radial gradient glow that follows the pointer position, driven by CSS custom properties updated via JavaScript `pointermove` events.

#### Scenario: Pointer enters card
- **WHEN** pointer moves over a glass card or stat panel
- **THEN** JS updates `--mx` and `--my` CSS variables on the element, and a `::after` pseudo-element renders a radial-gradient glow centered at the pointer

#### Scenario: Pointer leaves card
- **WHEN** pointer exits the card bounds
- **THEN** the glow opacity transitions to 0

### Requirement: Scrollbar styling
The theme system SHALL style scrollbars to match the dark/light aesthetic with thin tracks and translucent thumbs.

#### Scenario: Scrollbar appearance
- **WHEN** content overflows its container
- **THEN** scrollbar renders at 8px width, transparent track, and `rgba(255,255,255,0.08)` thumb (dark) or `hsl(var(--border))` thumb (light) with 3-4px border-radius

