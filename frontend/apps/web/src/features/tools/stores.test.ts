import { describe, expect, it } from 'vitest'

import { filterTools } from './stores'
import type { Tool } from './types'

const tools: Tool[] = [
  { tool_id: 'tool.time', tool_type: 'builtin', name: 'get_time', description: '获取时间', input_schema: {}, config: {}, enabled: true, implementation_available: true, version: 1 },
  { tool_id: 'tool.weather', tool_type: 'http', name: 'weather', description: '查询天气', input_schema: {}, config: {}, enabled: false, implementation_available: true, version: 1 },
]

describe('filterTools', () => {
  it('filters by keyword, type, and enabled state', () => {
    expect(filterTools(tools, { keyword: '天气', type: 'http', enabled: 'disabled' })).toHaveLength(1)
    expect(filterTools(tools, { keyword: '时间', type: 'all', enabled: 'enabled' })).toHaveLength(1)
  })
})
