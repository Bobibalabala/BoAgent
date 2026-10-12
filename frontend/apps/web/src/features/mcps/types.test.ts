import { describe, expect, it } from 'vitest'

import { normalizeMcpBindings } from './types'

describe('MCP binding helpers', () => {
  it('maps legacy IDs to wildcard bindings', () => {
    expect(normalizeMcpBindings(undefined, ['mcp.1'])).toEqual([{ mcp_id: 'mcp.1', allowed_tools: ['*'] }])
  })

  it('preserves empty and subset selections', () => {
    expect(normalizeMcpBindings([{ mcp_id: 'mcp.1', allowed_tools: [] }])).toEqual([{ mcp_id: 'mcp.1', allowed_tools: [] }])
    expect(normalizeMcpBindings([{ mcp_id: 'mcp.1', allowed_tools: ['raw_tool'] }])).toEqual([{ mcp_id: 'mcp.1', allowed_tools: ['raw_tool'] }])
  })
})
