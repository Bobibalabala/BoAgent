## MODIFIED Requirements

### Requirement: Agent editor SHALL provide a separate debug workspace
The Agent editor SHALL present configuration and debug conversation areas as independent workspaces. On desktop-sized viewports they SHALL appear side by side inside a fixed-height editor viewport; configuration and debug areas SHALL maintain independent scroll behavior, each area SHALL maintain its own state, and the debug stream SHALL NOT mutate unsaved editor values.

#### Scenario: Open an existing Agent editor
- **WHEN** an authorized user opens an existing Agent editor on a desktop-sized viewport
- **THEN** the page displays the saved Agent configuration and an independent debug conversation area within the available viewport height, without the configuration content increasing the outer page height

#### Scenario: Edit while debugging
- **WHEN** the user changes a configuration field while a debug stream is running
- **THEN** the editor marks the configuration dirty without changing already received debug messages or the active stream state

#### Scenario: Debug while editing
- **WHEN** the user receives debug output while configuration fields contain unsaved changes
- **THEN** the debug output remains visible and the editor values remain unchanged

#### Scenario: Configuration content exceeds desktop height
- **WHEN** the configuration form contains more content than the available desktop editor height
- **THEN** only the configuration form viewport scrolls while the editor toolbar and configuration navigation remain usable and the outer editor viewport does not grow

#### Scenario: Debug content exceeds desktop height
- **WHEN** the debug message list contains more content than the available desktop debug height
- **THEN** only the debug message viewport scrolls while the debug header, usage/error status, and composer remain visible

### Requirement: Debug workspace SHALL adapt to narrow viewports
The editor SHALL preserve usable configuration and debug interaction on narrow screens by switching from side-by-side panes to a vertically arranged or segmented layout. The narrow-screen page MAY scroll vertically, but it SHALL NOT overflow horizontally, and the debug viewport and composer SHALL retain their independent behavior.

#### Scenario: Render desktop split view
- **WHEN** the viewport meets the desktop breakpoint
- **THEN** configuration and debug panes are displayed side by side inside a fixed-height editor viewport with independent overflow behavior

#### Scenario: Render narrow view
- **WHEN** the viewport is narrower than the desktop breakpoint
- **THEN** the panes are arranged vertically or exposed through an equivalent accessible switcher without clipping the composer, and the page can scroll vertically to reach both workspaces

#### Scenario: Preserve debug scrolling on narrow view
- **WHEN** a narrow-screen debug message list exceeds the debug panel's available height
- **THEN** the message list scrolls inside the debug panel while the composer remains reachable and the page itself does not become horizontally scrollable

### Requirement: Debug composer SHALL remain fixed within its workspace
The debug input composer SHALL remain at the bottom of the debug area while only the message viewport scrolls. It SHALL provide clear disabled, running, sending, empty, and error states. On desktop-sized viewports the composer SHALL remain visible while the editor viewport is fixed; on narrow screens it SHALL remain visible within the debug panel as the page scrolls between vertically arranged workspaces.

#### Scenario: Keep composer visible
- **WHEN** the message list grows beyond the available debug height
- **THEN** the message list scrolls independently while the composer remains visible at the bottom of the debug workspace

#### Scenario: Prevent empty submission
- **WHEN** the composer contains only whitespace
- **THEN** the submit control remains disabled and no request is sent

#### Scenario: Submit while running
- **WHEN** a debug request is active
- **THEN** the composer prevents concurrent submission and provides a cancellation control

#### Scenario: Keep composer reachable on narrow screens
- **WHEN** the user scrolls the vertically arranged narrow-screen editor to the debug workspace
- **THEN** the composer is not pushed out by message content and remains reachable after scrolling the message viewport

## ADDED Requirements

### Requirement: Agent editor SHALL constrain content to the available viewport width
The Agent editor SHALL set shrinkable width constraints on its outer container, grid/flex children, configuration form, debug panel, and message content. Long names, prompts, Markdown, tool arguments, MCP data, and other untrusted-length content SHALL wrap or scroll within the responsible local container rather than increasing the editor or application width.

#### Scenario: Render long configuration values
- **WHEN** a prompt, resource name, or field value is longer than the available editor column width
- **THEN** the value wraps or scrolls within its field/card and no horizontal overflow is introduced at the page or application-shell level

#### Scenario: Render long debug payloads
- **WHEN** a debug message, tool argument, or tool result contains an unbroken long string or formatted JSON
- **THEN** the content remains accessible through wrapping or local horizontal scrolling inside the message detail and the editor width remains bounded by the viewport

#### Scenario: Resize the application viewport
- **WHEN** the browser is resized across desktop and narrow breakpoints
- **THEN** the editor recalculates its available width and height without persistent horizontal overflow or content hidden behind the global header
