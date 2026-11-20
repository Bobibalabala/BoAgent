## MODIFIED Requirements

### Requirement: Inject a compact Skill catalog into Agent context
The execution context SHALL include one compact Skill catalog entry per bound Skill containing `skill_id`, `name`, `description`, and `instructions_file` equal to `/skills/<skill_id>/SKILL.md`. It SHALL instruct the Agent to read the entry file with the existing workspace file tool when the task is relevant and then load referenced files progressively. It SHALL explicitly prohibit `skills://` URIs, `skills__list`, `tools.skills__list`, guessed Skill IDs, and any unregistered external Skill tool. It MUST NOT inject the full `SKILL.md` or all package file paths by default.

#### Scenario: Provide an explicit Skill entry path
- **WHEN** an Agent spec contains a bound Skill with indexed metadata
- **THEN** the system prompt includes its ID, name, description, and `/skills/<skill_id>/SKILL.md` path

#### Scenario: Progressively load Skill content
- **WHEN** the Agent determines a Skill is relevant
- **THEN** the prompt directs it to use the existing workspace read file tool for `SKILL.md`, and any further reference files are read only when the instructions require them

#### Scenario: Reject external Skill discovery instructions
- **WHEN** the Agent spec contains a bound Skill
- **THEN** the prompt explicitly rejects `skills://`, `skills__list`, `tools.skills__list`, guessed paths, and unregistered external Skill tools
