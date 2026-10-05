import { describe, expect, it } from 'vitest'

import { agentToValues, isAgentDirty, toAgentMutation } from './stores'

describe('agent editor state', () => {
  it('creates empty draft values', () => {
    expect(agentToValues()).toMatchObject({ name: '', agent_type: 'react', model_config: {}, tool_ids: [] })
  })

  it('detects and normalizes editable changes', () => {
    const values = agentToValues()
    values.name = '  Assistant  '
    values.description = '  description '
    expect(isAgentDirty(values, agentToValues())).toBe(true)
    expect(toAgentMutation(values)).toMatchObject({ name: 'Assistant', description: 'description', model_id: null })
  })
})
