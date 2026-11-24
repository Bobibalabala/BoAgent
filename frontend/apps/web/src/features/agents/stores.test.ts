import { describe, expect, it } from 'vitest'

import { agentToValues, DEFAULT_SYSTEM_PROMPT, isAgentDirty, toAgentMutation, updateChatRoleOption } from './stores'

describe('agent editor state', () => {
  it('creates role-based values with a required chat role', () => {
    expect(agentToValues()).toMatchObject({
      name: '',
      agent_type: 'react',
      model_config: { models: { chat: { model_id: '', config: {} } } },
      tool_ids: [],
      prompt: { system: DEFAULT_SYSTEM_PROMPT },
    })
  })

  it('keeps a saved custom system prompt', () => {
    expect(agentToValues({ prompt: { system: '自定义提示词', developer: null } } as never).prompt.system).toBe('自定义提示词')
  })

  it('keeps an existing empty system prompt empty', () => {
    expect(agentToValues({ prompt: { system: null, developer: null } } as never).prompt.system).toBeNull()
  })

  it('normalizes MCP bindings in the mutation payload', () => {
    const values = agentToValues()
    values.name = 'MCP assistant'
    values.mcp_bindings = [{ mcp_id: 'mcp.docs', allowed_tools: ['search'] }]

    expect(toAgentMutation(values)).toMatchObject({
      name: 'MCP assistant',
      mcp_bindings: [{ mcp_id: 'mcp.docs', allowed_tools: ['search'] }],
    })
  })

  it('updates chat options without nesting the role map into chat config', () => {
    const config = {
      models: {
        chat: { model_id: 'model.chat', config: {} },
        image_generation: { model_id: 'model.image', config: { size: '1024x1024' } },
      },
    }

    const updated = updateChatRoleOption(config, 'temperature', 0.7)

    expect(updated.models?.chat).toEqual({ model_id: 'model.chat', config: { temperature: 0.7 } })
    expect(updated.models?.chat?.config).not.toHaveProperty('models')
    expect(updated.models?.image_generation?.model_id).toBe('model.image')
  })

  it('detects and normalizes editable changes', () => {
    const values = agentToValues()
    values.name = '  Assistant  '
    values.description = '  description '
    expect(isAgentDirty(values, agentToValues())).toBe(true)
    expect(toAgentMutation(values)).toMatchObject({
      name: 'Assistant',
      description: 'description',
      model_config: { models: { chat: { model_id: '', config: {} } } },
    })
  })
})
