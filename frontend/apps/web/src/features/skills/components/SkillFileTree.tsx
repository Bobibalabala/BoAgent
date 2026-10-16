import { ChevronDown, ChevronRight, File, Folder, FolderOpen, MoreHorizontal } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

import type { SkillFile, SkillDraftFile } from '../types'

interface SkillFileTreeProps {
  files: Array<SkillFile | SkillDraftFile>
  folders?: string[]
  selectedPath: string | null
  onSelect: (path: string) => void
  onSelectFolder?: (path: string) => void
  onDeleteFolder?: (path: string) => void
  onFolderAction?: (path: string, action: 'new-file' | 'new-folder') => void}

interface TreeNode {
  name: string
  path: string
  isFile: boolean
  file?: SkillFile | SkillDraftFile
  children: TreeNode[]
}

function buildTree(files: Array<SkillFile | SkillDraftFile>, folders: string[] = []) {
  const root: TreeNode = { name: '', path: '', isFile: false, children: [] }
  for (const folder of folders) {
    let current = root
    const parts = folder.split('/')
    parts.forEach((part, index) => {
      const path = parts.slice(0, index + 1).join('/')
      let child = current.children.find((node) => node.name === part)
      if (!child) {
        child = { name: part, path, isFile: false, children: [] }
        current.children.push(child)
      }
      current = child
    })
  }
  for (const file of files) {
    let current = root
    const parts = file.path.split('/')
    parts.forEach((part, index) => {
      const path = parts.slice(0, index + 1).join('/')
      let child = current.children.find((node) => node.name === part)
      if (!child) {
        child = { name: part, path, isFile: index === parts.length - 1, children: [] }
        current.children.push(child)
      }
      if (index === parts.length - 1) child.file = file
      current = child
    })
  }
  return root.children.sort((left, right) => Number(left.isFile) - Number(right.isFile) || left.name.localeCompare(right.name))
}

export function SkillFileTree({ files, folders = [], selectedPath, onSelect, onSelectFolder, onDeleteFolder, onFolderAction }: SkillFileTreeProps) {
  const nodes = buildTree(files, folders)
  return (
    <nav aria-label="Skill 文件" className="space-y-1">
      {nodes.map((node) => <TreeNodeView key={node.path} node={node} selectedPath={selectedPath} onSelect={onSelect} onSelectFolder={onSelectFolder} onDeleteFolder={onDeleteFolder} onFolderAction={onFolderAction} depth={0} />)}
    </nav>
  )
}

function TreeNodeView({ node, selectedPath, onSelect, onSelectFolder, onDeleteFolder, onFolderAction, depth }: { node: TreeNode; selectedPath: string | null; onSelect: (path: string) => void; onSelectFolder?: (path: string) => void; onDeleteFolder?: (path: string) => void; onFolderAction?: (path: string, action: 'new-file' | 'new-folder') => void; depth: number }) {
  const [expanded, setExpanded] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const menuRef = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (!menuOpen) return
    const handlePointerDown = (event: PointerEvent) => {
      if (!menuRef.current?.contains(event.target as Node)) setMenuOpen(false)
    }
    document.addEventListener('pointerdown', handlePointerDown)
    return () => document.removeEventListener('pointerdown', handlePointerDown)
  }, [menuOpen])
  if (!node.isFile) {
    return <div className="space-y-1"><div role="button" tabIndex={0} className="flex min-h-9 w-full items-center gap-2 rounded-md px-2 py-1 text-left text-xs font-semibold text-muted-foreground transition-colors hover:bg-accent" style={{ paddingLeft: `${depth * 12 + 8}px` }} aria-expanded={expanded} onClick={() => { onSelectFolder?.(node.path); setExpanded((value) => !value) }} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelectFolder?.(node.path); setExpanded((value) => !value) } }}>{expanded ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}{expanded ? <FolderOpen className="h-4 w-4" /> : <Folder className="h-4 w-4" />}{node.name}{onDeleteFolder && <span ref={menuRef} className="relative ml-auto"><span role="button" tabIndex={0} className="block rounded p-1 hover:bg-accent" aria-label={`文件夹操作 ${node.path}`} onClick={(event) => { event.stopPropagation(); setMenuOpen((value) => !value) }}><MoreHorizontal className="h-4 w-4" /></span>{menuOpen && <div className="absolute right-0 top-8 z-20 min-w-36 rounded-md border bg-popover p-1 text-xs shadow-lg" onClick={(event) => event.stopPropagation()}><button type="button" className="block w-full rounded px-2 py-1.5 text-left hover:bg-accent" onClick={() => { setMenuOpen(false); onFolderAction?.(node.path, 'new-file') }}>新建文件</button><button type="button" className="block w-full rounded px-2 py-1.5 text-left hover:bg-accent" onClick={() => { setMenuOpen(false); onFolderAction?.(node.path, 'new-folder') }}>新建文件夹</button><button type="button" className="block w-full rounded px-2 py-1.5 text-left text-destructive hover:bg-destructive/10" onClick={() => { setMenuOpen(false); onDeleteFolder(node.path) }}>删除文件夹</button></div>}</span>}{expanded && node.children.map((child) => <TreeNodeView key={child.path} node={child} selectedPath={selectedPath} onSelect={onSelect} onSelectFolder={onSelectFolder} onDeleteFolder={onDeleteFolder} onFolderAction={onFolderAction} depth={depth + 1} />)}</div></div>
  }
  return <button type="button" className={`flex min-h-9 w-full items-center gap-2 rounded-md px-2 py-1 text-left text-sm transition-colors hover:bg-accent ${selectedPath === node.path ? 'bg-accent text-foreground' : 'text-muted-foreground'}`} style={{ paddingLeft: `${depth * 12 + 8}px` }} onClick={() => onSelect(node.path)}><File className="h-4 w-4 shrink-0" /><span className="truncate">{node.name}</span></button>
}
