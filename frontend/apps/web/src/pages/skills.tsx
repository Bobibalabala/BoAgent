import { FileArchive, Plus, RefreshCw, Search, Trash2, Upload } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Toast, type ToastTone } from '@/components/ui/toast'
import { skillService } from '@/features/skills/services'
import { formatSkillDate, skillFileCount, skillStatusLabel, skillVisibilityLabel, type Skill } from '@/features/skills/types'
import { useAuthStore } from '@/shared/stores/auth'

interface SkillFormValues { name: string; description: string; is_public: boolean }

const emptyValues: SkillFormValues = { name: '', description: 'Describe what this skill does.', is_public: false }

type VisibilityFilter = 'all' | 'public' | 'private'

export function SkillsPage() {
  const token = useAuthStore((state) => state.accessToken)
  const user = useAuthStore((state) => state.user)
  const navigate = useNavigate()
  const [items, setItems] = useState<Skill[]>([])
  const [keyword, setKeyword] = useState('')
  const [visibility, setVisibility] = useState<VisibilityFilter>('all')
  const [dialog, setDialog] = useState<'create' | 'upload' | null>(null)
  const [values, setValues] = useState(emptyValues)
  const [archive, setArchive] = useState<File | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [toast, setToast] = useState<{ message: string; tone: ToastTone } | null>(null)
  const [confirming, setConfirming] = useState<Skill | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  function notify(message: string, tone: ToastTone = 'error') { setToast({ message, tone }) }

  async function refresh() {
    if (!token) return
    setLoading(true)
    try { const result = await skillService.list(token); setItems(result.items) }
    catch (error) { notify(error instanceof Error ? error.message : 'Skill 列表加载失败') }
    finally { setLoading(false) }
  }

  useEffect(() => { void refresh() }, [token])

  const filteredItems = useMemo(() => items.filter((item) => {
    const query = keyword.trim().toLowerCase()
    const matchesKeyword = !query || item.name.toLowerCase().includes(query) || item.description.toLowerCase().includes(query)
    const matchesVisibility = visibility === 'all' || (visibility === 'public' ? item.is_public : !item.is_public)
    return matchesKeyword && matchesVisibility
  }), [items, keyword, visibility])

  async function uploadZip() {
    if (!token || !archive) { notify('请选择 ZIP 文件'); return }
    setSubmitting(true)
    try { const result = await skillService.uploadZip(archive, values.is_public, token); setDialog(null); setArchive(null); await refresh(); navigate(`/skills/${result.skill_id}`) }
    catch (error) { notify(error instanceof Error ? error.message : '上传 Skill 失败') }
    finally { setSubmitting(false) }
  }

  async function createTemplate() {
    if (!token || !values.name.trim()) { notify('请输入 Skill 名称'); return }
    setSubmitting(true)
    try { const result = await skillService.createTemplate({ name: values.name.trim(), description: values.description.trim() || 'Describe what this skill does.', is_public: values.is_public }, token); setDialog(null); navigate(`/skills/${result.skill_id}`) }
    catch (error) { notify(error instanceof Error ? error.message : '创建 Skill 失败') }
    finally { setSubmitting(false) }
  }

  async function removeSkill(item: Skill) {
    if (!token) return
    setSubmitting(true)
    try { await skillService.remove(item.skill_id, token); setItems((current) => current.filter((skill) => skill.skill_id !== item.skill_id)); setConfirming(null); notify('Skill 已删除', 'success') }
    catch (error) { notify(error instanceof Error ? error.message : '删除 Skill 失败') }
    finally { setSubmitting(false) }
  }

  function openCreate() { setValues(emptyValues); setDialog('create') }
  function openUpload() { setValues(emptyValues); setArchive(null); setDialog('upload') }

  return (
    <section className="skills-page mx-auto flex h-full min-h-0 max-w-7xl flex-col space-y-5 overflow-hidden">
      <header className="page-head"><div><div className="page-head__eyebrow">工作台 / Skill</div><h1 className="page-head__title">Skill 管理</h1><p className="page-head__desc">创建、上传并维护可复用的 Agent 能力。</p></div><div className="flex flex-wrap gap-2"><Button variant="outline" onClick={openUpload}><Upload />上传 ZIP</Button><Button onClick={openCreate}><Plus />新建 Skill</Button></div></header>
      <div className="flex flex-col gap-3 rounded-lg border bg-card p-4 md:flex-row"><label className="relative min-w-0 flex-1"><Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" /><Input aria-label="搜索 Skill 名称或描述" className="pl-9" placeholder="搜索 Skill 名称或描述" value={keyword} onChange={(event) => setKeyword(event.target.value)} /></label><select aria-label="可见性筛选" className="h-9 rounded-md border border-input bg-transparent px-3 text-sm" value={visibility} onChange={(event) => setVisibility(event.target.value as VisibilityFilter)}><option value="all">全部可见性</option><option value="public">公开</option><option value="private">私有</option></select><Button variant="ghost" size="icon" aria-label="刷新 Skill 列表" onClick={() => void refresh()}><RefreshCw className={loading ? 'animate-spin' : undefined} /></Button></div>
      <div className="min-h-0 flex-1 overflow-y-auto">{loading && <p className="py-8 text-center text-sm text-muted-foreground">正在加载 Skill…</p>}
      {!loading && filteredItems.length === 0 && <div className="rounded-lg border border-dashed p-12 text-center"><FileArchive className="mx-auto h-8 w-8 text-muted-foreground" /><p className="mt-3 text-sm text-muted-foreground">{items.length ? '没有匹配的 Skill。' : '暂无 Skill，先创建一个吧。'}</p>{!items.length && <div className="mt-4 flex justify-center gap-2"><Button variant="outline" onClick={openUpload}>上传 ZIP</Button><Button onClick={openCreate}>新建 Skill</Button></div>}</div>}
      {!loading && filteredItems.length > 0 && <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" style={{ gridAutoRows: '1fr' }}>{filteredItems.map((item) => <article key={item.skill_id} className="glass-card glass-card--lift cursor-pointer p-5" onClick={() => navigate(`/skills/${item.skill_id}`)}><div className="flex items-start justify-between gap-3"><div className="flex min-w-0 flex-col items-start gap-3"><div className="ac-icon"><FileArchive /></div><div className="min-w-0 w-full text-left"><h3 className="truncate font-semibold">{item.name}</h3><p className="mt-1 line-clamp-2 min-h-10 text-sm text-muted-foreground">{item.description}</p></div></div><span className={`shrink-0 rounded-full px-2 py-1 text-xs ${item.is_public ? 'bg-emerald-500/10 text-emerald-600' : 'bg-muted text-muted-foreground'}`}>{skillVisibilityLabel(item.is_public)}</span></div><div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground"><div className="flex flex-wrap items-center gap-x-4 gap-y-2"><span>{skillStatusLabel(item.status)}</span><span>{skillFileCount(item)} 个文件</span><span>{formatSkillDate(item.updated_at)}</span>{item.owner_id === user?.user_id && <span className="text-primary">我的 Skill</span>}</div>{item.owner_id === user?.user_id && <Button variant="ghost" size="icon" aria-label={`删除 ${item.name}`} title="删除" onClick={(event) => { event.stopPropagation(); setConfirming(item) }}><Trash2 /></Button>}</div></article>)}</div>}
      </div>

      <Dialog open={dialog !== null} onOpenChange={(open) => { if (!open && !submitting) setDialog(null) }}><DialogContent><DialogHeader><DialogTitle>{dialog === 'create' ? '新建 Skill' : '上传 Skill ZIP'}</DialogTitle><DialogDescription>{dialog === 'create' ? '输入名称后将按默认模板创建并进入统一编辑界面。' : '服务端会解压并校验 Skill 规范。'}</DialogDescription></DialogHeader>{dialog === 'create' ? <div className="space-y-4"><label className="block text-sm font-medium">Skill 名称 *<Input className="mt-2" maxLength={64} value={values.name} onChange={(event) => setValues({ ...values, name: event.target.value })} /></label><VisibilityChoice value={values.is_public} onChange={(checked) => setValues({ ...values, is_public: checked })} /><Button className="w-full" disabled={submitting} onClick={() => void createTemplate()}>{submitting ? '创建中…' : '创建 Skill'}</Button></div> : <div className="space-y-4"><label className="flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed p-8 text-sm text-muted-foreground hover:border-primary"><Upload className="h-7 w-7" /><span>{archive ? archive.name : '选择 ZIP 文件'}</span><input ref={inputRef} className="sr-only" type="file" accept=".zip,application/zip" onChange={(event) => setArchive(event.target.files?.[0] ?? null)} /></label><VisibilityChoice value={values.is_public} onChange={(checked) => setValues({ ...values, is_public: checked })} /><Button className="w-full" disabled={submitting} onClick={() => void uploadZip()}>{submitting ? '上传中…' : '上传 Skill'}</Button></div>}</DialogContent></Dialog>
      {toast && <Toast message={toast.message} tone={toast.tone} onClose={() => setToast(null)} />}
      {confirming && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4" role="presentation"><div className="w-full max-w-md rounded-lg border bg-card p-5 shadow-2xl" role="dialog" aria-modal="true" aria-label="确认删除 Skill"><p className="text-sm">确定删除“{confirming.name}”吗？删除后无法恢复。</p><div className="mt-5 flex justify-end gap-2"><Button variant="ghost" size="sm" disabled={submitting} onClick={() => setConfirming(null)}>取消</Button><Button variant="destructive" size="sm" disabled={submitting} onClick={() => void removeSkill(confirming)}>{submitting ? '删除中…' : '确定删除'}</Button></div></div></div>}
    </section>
  )
}

function VisibilityChoice({ value, onChange }: { value: boolean; onChange: (value: boolean) => void }) {
  return <label className="flex items-center justify-between rounded-md border p-3 text-sm"><span><span className="block font-medium">公开 Skill</span><span className="text-xs text-muted-foreground">其他用户可以绑定使用</span></span><Switch aria-label="公开 Skill" checked={value} onCheckedChange={onChange} /></label>
}
