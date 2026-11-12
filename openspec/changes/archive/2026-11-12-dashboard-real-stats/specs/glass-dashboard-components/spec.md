## MODIFIED Requirements

### Requirement: Bento statistics grid
The system SHALL provide a bento-style statistics grid for the dashboard, supporting asymmetric card spans (wide = 2 columns, tall = 2 rows) with glass surfaces and top highlight lines. All statistic values MUST come from the dashboard statistics endpoint; the grid MUST NOT render hard-coded or placeholder series.

#### Scenario: Grid layout rendering
- **WHEN** the dashboard page loads
- **THEN** system renders a CSS Grid with `grid-template-columns: repeat(4, 1fr)`, `grid-auto-rows: 128px`, and `gap: 16px`; cards with `.wide` span 2 columns, cards with `.tall` span 2 rows

#### Scenario: Stat card content
- **WHEN** a stat card is rendered
- **THEN** it displays a label (13px, `--fg-dim`), a large value (40px Space Grotesk, or 52px for tall cards), and an optional delta indicator (↑/↓ with teal/rose color)

#### Scenario: Conic progress ring
- **WHEN** a tall running-card stat includes a progress ring
- **THEN** system renders a circular element using `conic-gradient` with the primary teal color for the filled arc and `rgba(255,255,255,0.08)` for the remaining arc, with an inner cutout showing the percentage text

#### Scenario: No fabricated series are rendered
- **WHEN** the dashboard renders its statistic grid
- **THEN** no sparkline bar chart, no model distribution rows, and no hard-coded call counts appear, because the backend provides no historical or per-model series
