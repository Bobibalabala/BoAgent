import { describe, expect, it } from 'vitest'

import { agentToValues, DEFAULT_SYSTEM_PROMPT, isAgentDirty, toAgentMutation } from './stores'

describe('agent editor state', () => {
  it('creates empty draft values', () => {
    expect(agentToValues()).toMatchObject({ name: '', agent_type: 'react', model_config: {}, tool_ids: [], prompt: { system: DEFAULT_SYSTEM_PROMPT } })
  })

  it('keeps a saved custom system prompt', () => {
    expect(agentToValues({ prompt: { system: '自定义提示词', developer: null } } as never).prompt.system).toBe('自定义提示词')
  })

  it('keeps an existing empty system prompt empty', () => {
    expect(agentToValues({ prompt: { system: null, developer: null } } as never).prompt.system).toBeNull()
  })

  it('detects and normalizes editable changes', () => {
    const values = agentToValues()
    values.name = '  Assistant  '
    values.description = '  description '
    expect(isAgentDirty(values, agentToValues())).toBe(true)
    expect(toAgentMutation(values)).toMatchObject({ name: 'Assistant', description: 'description', model_id: null })
  })
})
