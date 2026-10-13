import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { agentService } from '../services'
import { VersionPanel } from './VersionPanel'

vi.mock('../services', () => ({
  agentService: {
    listVersions: vi.fn(),
    publish: vi.fn(),
    rollback: vi.fn(),
  },
}))

function version(id: string, versionNumber: number, publishedAt = 1700000000000) {
  return { version_id: id, agent_id: 'agent.1', version: versionNumber, published_by: 'user.1', published_at: publishedAt, snapshot: {} }
}

describe('VersionPanel', () => {
  const onChanged = vi.fn(async () => {})
  const onError = vi.fn()
  const onSuccess = vi.fn()

  it('renders the published history with the current version marked', async () => {
    vi.mocked(agentService.listVersions).mockResolvedValue([version('v3', 3), version('v2', 2)])
    render(<VersionPanel agentId="agent.1" token="token" currentVersionId="v3" onChanged={onChanged} onError={onError} onSuccess={onSuccess} />)
    await userEvent.setup().click(await screen.findByRole('button', { name: '查看版本' }))
    expect(await screen.findByText('v3')).toBeInTheDocument()
    expect(screen.getByText('v2')).toBeInTheDocument()
    expect(screen.getByText('当前')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '/v3/' })).not.toBeInTheDocument()
  })

  it('publishes a new version and reloads the history', async () => {
    const user = userEvent.setup()
    vi.mocked(agentService.listVersions).mockResolvedValue([])
    vi.mocked(agentService.publish).mockResolvedValue(version('v1', 1))
    render(<VersionPanel agentId="agent.1" token="token" onChanged={onChanged} onError={onError} onSuccess={onSuccess} />)
    await user.click(await screen.findByRole('button', { name: '发布新版本' }))
    await waitFor(() => expect(agentService.publish).toHaveBeenCalledWith('agent.1', {}, 'token'))
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith('Agent 已发布新版本'))
  })

  it('confirms rollback to the selected version', async () => {
    const user = userEvent.setup()
    vi.mocked(agentService.listVersions).mockResolvedValue([version('v2', 2), version('v1', 1)])
    render(<VersionPanel agentId="agent.1" token="token" currentVersionId="v2" onChanged={onChanged} onError={onError} onSuccess={onSuccess} />)
    await user.click(await screen.findByRole('button', { name: '查看版本' }))
    await user.click(await screen.findByRole('button', { name: '回滚' }))
    await user.click(await screen.findByRole('button', { name: '确认回滚' }))
    await waitFor(() => expect(agentService.rollback).toHaveBeenCalledWith('agent.1', 'v1', 'token'))
    await waitFor(() => expect(onChanged).toHaveBeenCalledWith('agent.1'))
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith('已回滚到 v1'))
  })

  it('surfaces a load error through the error callback', async () => {
    vi.mocked(agentService.listVersions).mockRejectedValue(new Error('加载失败'))
    render(<VersionPanel agentId="agent.1" token="token" onChanged={onChanged} onError={onError} onSuccess={onSuccess} />)
    await waitFor(() => expect(onError).toHaveBeenCalledWith('加载失败'))
  })
})