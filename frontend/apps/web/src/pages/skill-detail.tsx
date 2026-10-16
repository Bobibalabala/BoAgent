import { ArrowLeft, FilePlus2, FolderPlus, LoaderCircle, Save, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { Toast, type ToastTone } from '@/components/ui/toast'
import { SkillFileTree } from '@/features/skills/components/SkillFileTree'
import { MarkdownContent } from '@/features/agents/components/MarkdownContent'
import { skillService } from '@/features/skills/services'
import { createSkillDraft, formatSkillDate, skillStatusLabel, skillVisibilityLabel, type Skill, type SkillDraftFile } from '@/features/skills/types'
import { useAuthStore } from '@/shared/stores/auth'

export function SkillDetailPage() {
  const { skillId } = useParams<{ skillId: string }>()
  const isCreate = !skillId
  const token = useAuthStore((state) => state.accessToken)
  const user = useAuthStore((state) => state.user)
  const navigate = useNavigate()
  const [skill, setSkill] = useState<Skill | null>(null)
  const [draftFiles, setDraftFiles] = useState<SkillDraftFile[]>(() => createSkillDraft().files)
  const [draftFolders, setDraftFolders] = useState<string[]>(() => createSkillDraft().folders)
  const [virtualFolders, setVirtualFolders] = useState<string[]>([])
  const [draftPublic, setDraftPublic] = useState(false)
  const [selectedPath, setSelectedPath] = useState<string | null>(null)
  const [content, setContent] = useState('')
  const [contentType, setContentType] = useState('text/markdown')
  const [savedContent, setSavedContent] = useState('')
  const [savedDraft, setSavedDraft] = useState(() => JSON.stringify({ ...createSkillDraft() }))
  const [loading, setLoading] = useState(true)
  const [fileLoading, setFileLoading] = useState(false)
  const [preview, setPreview] = useState(false)
  const [saving, setSaving] = useState(false)
  const [dialogOpen, setDialogOpen] = useState<'file' | 'folder' | null>(null)
  const [confirmMessage, setConfirmMessage] = useState<string | null>(null)
  const [confirmAction, setConfirmAction] = useState<(() => void) | null>(null)
  const [newFolderPath, setNewFolderPath] = useState('')
  const [newFileName, setNewFileName] = useState('')
  const [activeFolder, setActiveFolder] = useState('')
  const [toast, setToast] = useState<{ message: string; tone: ToastTone } | null>(null)
  const canManage = isCreate || skill?.owner_id === user?.user_id
  const isDirty = isCreate ? JSON.stringify({ files: draftFiles, folders: draftFolders, is_public: draftPublic }) !== savedDraft : content !== savedContent

  function notify(message: string, tone: ToastTone = 'error') { setToast({ message, tone }) }

  async function loadSkill() {
    if (isCreate) { setLoading(false); setSelectedPath('SKILL.md'); return }
    if (!token || !skillId) return
    setLoading(true)
    try {
      const result = await skillService.get(skillId, token)
      setSkill(result)
      const firstPath = selectedPath && result.files.some((file) => file.path === selectedPath) ? selectedPath : result.files[0]?.path ?? null
      setSelectedPath(firstPath)
    } catch (error) { notify(error instanceof Error ? error.message : 'Skill 加载失败') }
    finally { setLoading(false) }
  }

  useEffect(() => { void loadSkill() }, [isCreate, skillId, token])

  useEffect(() => {
    if (isCreate) {
      const selected = draftFiles.find((file) => file.path === selectedPath)
      setContent(selected?.content ?? '')
      setSavedContent(selected?.content ?? '')
      setContentType(selected?.content_type ?? guessContentType(selectedPath ?? ''))
      return
    }
    if (!token || !skillId || !selectedPath) return
    let active = true
    setContent('')
    setSavedContent('')
    setFileLoading(true)
    void skillService.getFile(skillId, selectedPath, token).then((result) => { if (active) { setContent(result.content); setSavedContent(result.content); setContentType(result.content_type) } }).catch((error) => { if (active) notify(error instanceof Error ? error.message : '文件读取失败') }).finally(() => { if (active) setFileLoading(false) })
    return () => { active = false }
  }, [draftFiles, isCreate, selectedPath, skillId, token])

  function updateContent(value: string) {
    setContent(value)
    if (isCreate && selectedPath) setDraftFiles((files) => files.map((file) => file.path === selectedPath ? { ...file, content: value } : file))
  }

  function askConfirm(message: string, action: () => void) {
    setConfirmMessage(message)
    setConfirmAction(() => action)
  }

  function resolveConfirm(accepted: boolean) {
    const action = confirmAction
    setConfirmMessage(null)
    setConfirmAction(null)
    if (accepted) action?.()
  }

  function selectFile(path: string) {
    if (path === selectedPath || !isDirty) { setSelectedPath(path); return }
    askConfirm('当前文件有未保存的更改，确定切换文件吗？', () => setSelectedPath(path))
  }

  async function saveFile() {
    if (isCreate) {
      if (!token || saving) return
      setSaving(true)
      const draftSnapshot = { files: draftFiles, folders: draftFolders, is_public: draftPublic }
      try { const result = await skillService.createFromFiles(draftSnapshot, token); setSavedDraft(JSON.stringify(draftSnapshot)); navigate(`/skills/${result.skill_id}`, { replace: true }); notify('Skill 已保存', 'success') }
      catch (error) { notify(error instanceof Error ? error.message : 'Skill 保存失败') }
      finally { setSaving(false) }
      return
    }
    if (!token || !skillId || !selectedPath || !canManage || saving) return
    setSaving(true)
    try { const result = await skillService.upsertFile(skillId, selectedPath, { path: selectedPath, content, content_type: contentType }, token); setSkill(result); setSavedContent(content); notify('文件已保存', 'success') }
    catch (error) { notify(error instanceof Error ? error.message : '文件保存失败') }
    finally { setSaving(false) }
  }

  async function createFile() {
    if (!newFileName.trim() || !canManage) return
    const fileName = newFileName.trim()
    const folder = activeFolder
    const path = folder ? `${folder}/${fileName}` : fileName
    if (isCreate) {
      if (draftFiles.some((file) => file.path === path)) { notify('文件已存在'); return }
      const file = { path, content: '', content_type: guessContentType(path) }
      setDraftFiles((files) => [...files, file]); setDialogOpen(null); setNewFolderPath(''); setNewFileName(''); setSelectedPath(path); return
    }
    if (!token || !skillId || !skill) {
      notify('Skill 尚未加载完成，请稍后重试')
      return
    }
    setSaving(true)
    try { const result = await skillService.upsertFile(skill.skill_id, path, { path, content: '', content_type: guessContentType(path) }, token); setSkill(result); setDialogOpen(null); setNewFolderPath(''); setNewFileName(''); setSelectedPath(path); notify('文件已创建', 'success') }
    catch (error) { notify(error instanceof Error ? error.message : '文件创建失败') }
    finally { setSaving(false) }
  }

  async function createFolder() {
    const folderName = newFolderPath.trim().replace(/^\/+|\/+$/g, '')
    if (!folderName) { notify('请输入文件夹名称'); return }
    const path = activeFolder ? `${activeFolder}/${folderName}` : folderName
    if (visibleFolders.includes(path)) { notify('文件夹已存在'); return }
    const keepPath = `${path}/.keep`
    if (isCreate) {
      setDraftFolders((folders) => [...folders, path].sort())
      setDraftFiles((files) => files.some((file) => file.path === keepPath) ? files : [...files, { path: keepPath, content: '', content_type: 'application/octet-stream' }])
      setVirtualFolders((folders) => folders.includes(path) ? folders : [...folders, path].sort())
      setDialogOpen(null)
      setNewFolderPath('')
      notify(`文件夹“${folderName}”已创建`, 'success')
      return
    }
    if (!token || !skill) { notify('Skill 尚未加载完成，请稍后重试'); return }
    setSaving(true)
    try {
      const result = await skillService.upsertFile(skill.skill_id, keepPath, { path: keepPath, content: '', content_type: 'application/octet-stream' }, token)
      setSkill(result)
      setDialogOpen(null)
      setNewFolderPath('')
      notify(`文件夹“${folderName}”已创建`, 'success')
    } catch (error) {
      notify(error instanceof Error ? error.message : '文件夹创建失败')
    } finally {
      setSaving(false)
    }
  }

  function folderAction(path: string, action: 'new-file' | 'new-folder') {
    setActiveFolder(path)
    setDialogOpen(action === 'new-file' ? 'file' : 'folder')
  }
  async function deleteFolder(path: string) {
    if (!canManage) return
    askConfirm(`确定删除文件夹“${path}”及其全部文件吗？`, () => void applyDeleteFolder(path))
  }

  async function applyDeleteFolder(path: string) {
    const prefix = `${path}/`
    if (isCreate) {
      setDraftFolders((folders) => folders.filter((folder) => folder !== path && !folder.startsWith(prefix)))
      setDraftFiles((files) => files.filter((file) => !file.path.startsWith(prefix)))
      setVirtualFolders((folders) => folders.filter((folder) => folder !== path && !folder.startsWith(prefix)))
      if (selectedPath?.startsWith(prefix)) setSelectedPath('SKILL.md')
      notify('文件夹已删除', 'success')
      return
    }
    if (!token || !skill) return
    const files = skill.files.filter((file) => file.path.startsWith(prefix))
    setSaving(true)
    try {
      let next = skill
      for (const file of files) next = await skillService.deleteFile(skill.skill_id, file.path, token)
      setSkill(next)
      if (selectedPath?.startsWith(prefix)) setSelectedPath(next.files[0]?.path ?? null)
      notify('文件夹已删除', 'success')
    } catch (error) { notify(error instanceof Error ? error.message : '文件夹删除失败') }
    finally { setSaving(false) }
  }

  async function deleteFile() {
    if (!selectedPath || selectedPath === 'SKILL.md' || !canManage) return
    const remove = async () => {
      if (isCreate) { setDraftFiles((files) => files.filter((file) => file.path !== selectedPath)); setSelectedPath('SKILL.md'); return }
      if (!token || !skillId) return
      setSaving(true)
      try { const result = await skillService.deleteFile(skillId, selectedPath, token); setSkill(result); setSelectedPath(result.files[0]?.path ?? null); notify('文件已删除', 'success') }
      catch (error) { notify(error instanceof Error ? error.message : '文件删除失败') }
      finally { setSaving(false) }
    }
    askConfirm(`确定删除“${selectedPath}”吗？`, () => void remove())
  }

  async function changeVisibility(isPublic: boolean) {
    if (!token || !skillId || !canManage || isPublic === skill?.is_public) return
    askConfirm(isPublic ? '公开后，其他用户可以绑定使用此 Skill。确定继续吗？' : '改为私有后，其他用户将无法继续使用此 Skill。确定继续吗？', () => void applyVisibility(isPublic))
  }

  async function applyVisibility(isPublic: boolean) {
    if (!token || !skillId) return
    try { const result = await skillService.setVisibility(skillId, isPublic, token); setSkill(result); notify('可见性已更新', 'success') }
    catch (error) { notify(error instanceof Error ? error.message : '可见性更新失败') }
  }

  async function removeSkill() {
    if (!token || !skillId || !canManage) return
    askConfirm(`确定删除“${skill?.name}”吗？`, () => void applyRemoveSkill())
  }

  async function applyRemoveSkill() {
    if (!token || !skillId) return
    try { await skillService.remove(skillId, token); navigate('/skills') }
    catch (error) { notify(error instanceof Error ? error.message : 'Skill 删除失败') }
  }

  function leave() {
    if (!isDirty) { navigate('/skills'); return }
    askConfirm('当前有未保存的更改，确定离开吗？', () => navigate('/skills'))
  }

  const selectedFile = isCreate ? draftFiles.find((file) => file.path === selectedPath) : skill?.files.find((file) => file.path === selectedPath)
  const selectedFileSize = selectedFile && 'size' in selectedFile ? selectedFile.size : selectedFile?.content.length ?? 0
  const visibleFiles = isCreate ? draftFiles : skill?.files ?? []
  const visibleFolders = isCreate ? draftFolders : [...folderPaths(visibleFiles), ...virtualFolders.filter((folder) => !folderPaths(visibleFiles).includes(folder))]
  if (loading) return <p className="py-16 text-center text-sm text-muted-foreground">正在加载 Skill…</p>
  if (!isCreate && !skill) return <section className="space-y-4"><Button variant="ghost" onClick={() => navigate('/skills')}><ArrowLeft />返回 Skill 列表</Button><p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">无法加载 Skill。</p></section>

  return <section className="mx-auto flex min-h-0 w-full max-w-[1420px] flex-col gap-4"><header className="flex flex-wrap items-start justify-between gap-3 border-b pb-4"><div className="flex min-w-0 items-start gap-3"><Button variant="ghost" size="icon" aria-label="返回 Skill 列表" onClick={leave}><ArrowLeft /></Button><div className="min-w-0"><div className="text-xs text-muted-foreground">工作台 / Skill</div><h1 className="mt-1 truncate text-2xl font-semibold">{isCreate ? '新建 Skill' : skill?.name}</h1><p className="mt-1 max-w-2xl text-sm text-muted-foreground">{isCreate ? '编辑模板文件，点击保存后才会上传并创建 Skill。' : skill?.description}</p>{isCreate ? <label className="mt-3 flex items-center gap-2 text-sm"><span>公开 Skill</span><Switch aria-label="公开 Skill" checked={draftPublic} onCheckedChange={setDraftPublic} /></label> : <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted-foreground"><span>{skillVisibilityLabel(skill?.is_public ?? false)}</span><span>{skillStatusLabel(skill?.status ?? 3)}</span><span>更新于 {formatSkillDate(skill?.updated_at ?? Date.now())}</span></div>}</div></div><div className="flex flex-wrap items-center gap-2">{!isCreate && canManage && <label className="flex items-center gap-2 rounded-md border px-3 py-2 text-xs"><span>公开 Skill</span><Switch aria-label="Skill 可见性" checked={skill?.is_public ?? false} onCheckedChange={(checked) => void changeVisibility(checked)} /></label>}{!isCreate && canManage && <Button variant="destructive" size="sm" onClick={() => void removeSkill()}><Trash2 />删除 Skill</Button>}{canManage && <Button size="sm" disabled={!isDirty || saving || fileLoading} onClick={() => void saveFile()}>{saving ? <LoaderCircle className="animate-spin" /> : <Save />}{saving ? '保存中…' : '保存 Skill'}</Button>}</div></header><div className="grid min-h-[560px] min-w-0 gap-4 lg:grid-cols-[240px_minmax(0,1fr)]"><aside className="min-w-0 rounded-lg border bg-card p-3"><div className="mb-3 flex items-center justify-between"><h2 className="text-sm font-semibold">文件</h2>{canManage && <div className="flex items-center gap-1"><Button variant="ghost" size="icon" aria-label="新建文件" onClick={() => setDialogOpen('file')}><FilePlus2 /></Button><Button variant="ghost" size="icon" aria-label="新建文件夹" onClick={() => setDialogOpen('folder')}><FolderPlus /></Button></div>}</div><SkillFileTree files={visibleFiles} folders={visibleFolders} selectedPath={selectedPath} onSelect={selectFile} onSelectFolder={setActiveFolder} onDeleteFolder={canManage ? (path) => void deleteFolder(path) : undefined} onFolderAction={canManage ? folderAction : undefined} /></aside><main className="flex min-w-0 flex-col rounded-lg border bg-card p-4"><div className="flex flex-wrap items-center justify-between gap-2 border-b pb-3"><div className="min-w-0"><h2 className="truncate font-medium">{selectedPath ?? '未选择文件'}</h2><p className="text-xs text-muted-foreground">{selectedFile ? `${selectedFileSize} bytes · ${selectedFile.content_type}` : '选择一个文件开始查看'}</p></div><div className="flex gap-2">{selectedPath?.toLowerCase().endsWith('.md') && <Button variant="outline" size="sm" onClick={() => setPreview((value) => !value)}>{preview ? '编辑 md' : '预览 md'}</Button>}{canManage && selectedPath && <Button variant="ghost" size="sm" disabled={selectedPath === 'SKILL.md' || saving} onClick={() => void deleteFile()}><Trash2 />删除</Button>}{!isCreate && canManage && selectedPath && <Button size="sm" disabled={!isDirty || saving || fileLoading} onClick={() => void saveFile()}>{saving ? <LoaderCircle className="animate-spin" /> : <Save />}{saving ? '保存中…' : '保存'}</Button>}</div></div>{selectedPath === 'SKILL.md' && <p className="mt-3 text-xs text-muted-foreground">SKILL.md 是 Skill 必需文件，不能删除。</p>}{preview && selectedPath?.toLowerCase().endsWith('.md') ? <article className="mt-3 min-h-0 flex-1 overflow-auto rounded-md border p-5"><MarkdownContent content={content} /></article> : <Textarea aria-label={`编辑 ${selectedPath ?? '文件'}`} className="mt-3 min-h-0 flex-1 resize-none font-mono text-sm leading-6" readOnly={!canManage} disabled={fileLoading || !selectedPath} value={content} onChange={(event) => updateContent(event.target.value)} placeholder={fileLoading ? '正在读取文件…' : '请选择文件'} />}</main></div>{toast && <Toast message={toast.message} tone={toast.tone} onClose={() => setToast(null)} />}
    {confirmMessage && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4" role="presentation"><div className="w-full max-w-md rounded-lg border bg-card p-5 shadow-2xl" role="dialog" aria-modal="true" aria-label="确认操作"><p className="text-sm text-foreground">{confirmMessage}</p><div className="mt-5 flex justify-end gap-2"><Button variant="ghost" size="sm" onClick={() => resolveConfirm(false)}>取消</Button><Button size="sm" onClick={() => resolveConfirm(true)}>确定</Button></div></div></div>}
    <Dialog open={dialogOpen !== null} onOpenChange={(open) => { if (!saving && !open) setDialogOpen(null) }}><DialogContent><DialogHeader><DialogTitle>{dialogOpen === 'folder' ? '新建文件夹' : '新建文件'}</DialogTitle><DialogDescription>{dialogOpen === 'folder' ? `将在“${activeFolder || '根目录'}”下创建文件夹，空文件夹仅显示在编辑器中。` : `将在“${activeFolder || '根目录'}”下创建文件。`}</DialogDescription></DialogHeader><div className="space-y-4">{dialogOpen === 'folder' && <p className="rounded-md bg-muted/50 px-3 py-2 text-sm text-muted-foreground">父目录：{activeFolder || '根目录'}</p>}{dialogOpen === 'folder' ? <label className="block text-sm font-medium">文件夹名称<Input className="mt-2" value={newFolderPath} onChange={(event) => setNewFolderPath(event.target.value)} /></label> : <label className="block text-sm font-medium">文件名<Input className="mt-2" value={newFileName} onChange={(event) => setNewFileName(event.target.value)} /></label>}<Button className="w-full" disabled={saving || (dialogOpen === 'file' ? !newFileName.trim() : !newFolderPath.trim())} onClick={() => void (dialogOpen === 'file' ? createFile() : createFolder())}>{dialogOpen === 'folder' ? '创建文件夹' : saving ? '创建中…' : '创建文件'}</Button></div></DialogContent></Dialog>
  </section>
}

function folderPaths(files: Array<{ path: string }>) {
  const folders = new Set<string>()
  for (const file of files) {
    const parts = file.path.split('/')
    for (let index = 1; index < parts.length; index += 1) folders.add(parts.slice(0, index).join('/'))
  }
  return [...folders].sort()
}

function guessContentType(path: string) {
  if (path.endsWith('.md')) return 'text/markdown'
  if (path.endsWith('.json')) return 'application/json'
  if (path.endsWith('.yaml') || path.endsWith('.yml')) return 'text/yaml'
  if (path.endsWith('.py')) return 'text/x-python'
  if (path.endsWith('.js') || path.endsWith('.ts')) return 'text/javascript'
  return 'text/plain'
}
