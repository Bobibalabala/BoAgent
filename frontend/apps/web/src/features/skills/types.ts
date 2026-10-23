export type SkillStatus = 0 | 1 | 2 | 3

export interface SkillFile {
  path: string
  object_key: string
  size: number
  content_type: string
}

export interface Skill {
  skill_id: string
  owner_id: string
  name: string
  description: string
  is_public: boolean
  status: number
  files: SkillFile[]
  created_at: number
  updated_at: number
}

export interface SkillListResponse {
  items: Skill[]
  total: number
}

export interface SkillMutationValues {
  name: string
  description: string
  is_public: boolean
}

export interface SkillFileContent {
  path: string
  content: string
  content_type: string
}

export interface SkillDraftFile {
  path: string
  content: string
  content_type: string
}

export interface SkillDraft {
  files: SkillDraftFile[]
  folders: string[]
  is_public: boolean
}

export function createSkillDraft(): SkillDraft {
  return {
    is_public: false,
    folders: ['references', 'scripts', 'assets'],
    files: [
      { path: 'SKILL.md',
      content: '---\nname: my-skill\ndescription: Describe what this skill does.\n---\n\n# My Skill\n\nDescribe the workflow, constraints, and expected output for this skill.\n',
      content_type: 'text/markdown',
      },
      { path: 'references/.keep', content: '', content_type: 'application/octet-stream' },
      { path: 'scripts/.keep', content: '', content_type: 'application/octet-stream' },
      { path: 'assets/.keep', content: '', content_type: 'application/octet-stream' },
    ],
  }
}

export const skillStatusLabels: Record<SkillStatus, string> = {
  0: '草稿',
  1: '就绪',
  2: '删除中',
  3: '无效',
}

export function skillStatusLabel(status: number) {
  return skillStatusLabels[status as SkillStatus] ?? '未知状态'
}

export function skillVisibilityLabel(isPublic: boolean) {
  return isPublic ? '公开' : '私有'
}

export function skillFileCount(skill: Pick<Skill, 'files'>) {
  return skill.files.length
}

export function formatSkillDate(timestamp: number) {
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(timestamp))
}
