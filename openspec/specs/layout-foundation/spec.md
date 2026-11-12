# layout-foundation Specification

## Purpose
TBD - created by archiving change frontend-foundation. Update Purpose after archive.
## Requirements
### Requirement: Application header component
The system SHALL provide a header component displayed at the top of all pages containing branding, navigation controls, and user actions.

#### Scenario: Header display
- **WHEN** user views any page
- **THEN** system displays the header with BoAgent branding on the left

#### Scenario: Theme toggle placement
- **WHEN** user views the header
- **THEN** system displays the theme toggle control in the top-right area

#### Scenario: Header responsiveness
- **WHEN** viewport width changes
- **THEN** header maintains proper layout and remains accessible

### Requirement: Sidebar component placeholder
The system SHALL provide a collapsible sidebar component for navigation, supporting an expanded state (248px) and a collapsed state (72px) with smooth width transition.

#### Scenario: Sidebar structure exists
- **WHEN** layout is rendered
- **THEN** system includes a sidebar container in the layout hierarchy with glassmorphic background

#### Scenario: Sidebar expanded state
- **WHEN** sidebar is in expanded state
- **THEN** it displays at 248px width with nav item icons and text labels, brand mark with "BoAgent" name, and a footer card with user avatar and role

#### Scenario: Sidebar collapsed state
- **WHEN** user clicks the collapse button
- **THEN** sidebar transitions to 72px width over 0.25s, hiding text labels and showing only icons; nav items display tooltips on hover with the label text

#### Scenario: Tooltip on collapsed nav items
- **WHEN** sidebar is collapsed and user hovers a nav item
- **THEN** a tooltip appears to the right of the icon showing the nav label, styled with `--bg-2` background, glass border, and slide-in animation

### Requirement: Main content area
The system SHALL provide a main content area component that is centered with a max-width constraint and accounts for header and sidebar presence.

#### Scenario: Content area positioning
- **WHEN** page is rendered
- **THEN** main content area is positioned to the right of the sidebar and below the header, with `max-width: 1440px` and `margin: 0 auto` for centering

#### Scenario: Content area flexibility
- **WHEN** different pages are displayed
- **THEN** content area expands to fill available space up to the max-width, with consistent padding (28px top, 40px sides, 60px bottom)

### Requirement: Responsive layout behavior
The layout components SHALL adapt to different viewport sizes maintaining usability across desktop and tablet breakpoints.

#### Scenario: Desktop layout
- **WHEN** viewport width is greater than 1024px
- **THEN** system displays full header, sidebar, and content area side by side

#### Scenario: Tablet layout
- **WHEN** viewport width is between 768px and 1024px
- **THEN** sidebar collapses to icon-only mode automatically; bento grid reduces to 2 columns

#### Scenario: Mobile layout
- **WHEN** viewport width is less than 768px
- **THEN** sidebar is hidden; main content takes full width with reduced padding; bento grid becomes single column

### Requirement: Layout component extensibility
Layout components SHALL be structured to allow easy addition of navigation items, user menus, and other controls in future development.

#### Scenario: Component composition
- **WHEN** developers add new navigation elements
- **THEN** components accept children or configuration props without structural changes

#### Scenario: Style consistency
- **WHEN** new elements are added to layout components
- **THEN** they inherit theme variables and maintain visual consistency

### Requirement: Collapsible divider with integrated notch button
The sidebar SHALL render its right-edge divider as a pseudo-element 1px line that forms a notch (gap) at the vertical center, where the collapse button sits flush on the line.

#### Scenario: Divider line rendering
- **WHEN** sidebar is displayed
- **THEN** a 1px vertical line appears at the sidebar's right edge, drawn via `::before` pseudo-element with `clip-path` creating a ±28px gap at 50% vertical center

#### Scenario: Collapse button position
- **WHEN** sidebar is in either expanded or collapsed state
- **THEN** the collapse button remains positioned at `right: -10px` straddling the divider line, visually integrated with the notch as one continuous element

#### Scenario: Button arrow direction
- **WHEN** sidebar is expanded
- **THEN** the DArrowLeft icon points left («), indicating "collapse" action

#### Scenario: Button arrow flips when collapsed
- **WHEN** sidebar is collapsed
- **THEN** the icon rotates 180° to point right (»), indicating "expand" action

### Requirement: Aurora background layer
The layout SHALL include a fixed-position decorative background layer behind all content, consisting of a grid pattern, three drifting aurora blobs, and an SVG noise overlay.

#### Scenario: Background rendering
- **WHEN** any page loads
- **THEN** a fixed `z-index: 0` layer renders with: a 56px grid pattern masked with radial fade, three blurred radial-gradient blobs (teal, violet, cyan) with independent drift animations (18-26s), and a fractalNoise SVG overlay

#### Scenario: Content stacking
- **WHEN** content is rendered
- **THEN** all app content sits at `z-index: 1` or higher, above the background layer

#### Scenario: Reduced motion
- **WHEN** user prefers reduced motion
- **THEN** blob drift animations are disabled; blobs remain static

### Requirement: Page header with eyebrow and gradient title
The layout SHALL provide a page header pattern with an eyebrow label (uppercase, teal dot indicator), a gradient title, and right-aligned action buttons.

#### Scenario: Eyebrow rendering
- **WHEN** a page header is displayed
- **THEN** an eyebrow line appears above the title: 12px uppercase text with 0.16em letter-spacing in teal color, preceded by a 6px pulsing dot with teal glow

#### Scenario: Gradient title
- **WHEN** the page title (h1) is rendered
- **THEN** it uses 38px Space Grotesk font-weight 700 with a vertical gradient from white (30%) to gray, clipped to text

#### Scenario: Action buttons alignment
- **WHEN** action buttons are present in the header
- **THEN** they are right-aligned at the bottom of the header, using ghost and primary button variants

### Requirement: Dashboard navigation entry
The sidebar "工作台" group SHALL contain a dashboard entry pointing to `/`, placed before the Agent, Skill, model, and tool entries. The entry SHALL use an icon, a text label, and the same tooltip metadata as other nav items so the collapsed sidebar remains usable.

#### Scenario: Dashboard entry is present and first
- **WHEN** an authenticated user views the sidebar
- **THEN** the workspace group's first nav item is the dashboard entry labeled with the dashboard name, linking to `/`

#### Scenario: Dashboard entry highlights only on the dashboard route
- **WHEN** the user is on `/`
- **THEN** the dashboard nav item is marked active

#### Scenario: Other routes do not highlight the dashboard entry
- **WHEN** the user is on `/agents` or any other non-root route
- **THEN** the dashboard nav item is not marked active, while the matching section's nav item is

#### Scenario: Collapsed sidebar keeps the entry usable
- **WHEN** the sidebar is collapsed and the user hovers the dashboard entry
- **THEN** the tooltip shows the dashboard label, same as other nav items

