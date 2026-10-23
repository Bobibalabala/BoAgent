import { api } from '@/shared/utils/api'

import type { Skill, SkillDraft, SkillFileContent, SkillListResponse, SkillMutationValues } from './types'

function encodePath(path: string) {
  return path.split('/').map((part) => encodeURIComponent(part)).join('/')
}

export const skillService = {
  list(token: string) {
    return api.get<SkillListResponse>('/skills/', token)
  },

  get(skillId: string, token: string) {
    return api.get<Skill>(`/skills/${encodeURIComponent(skillId)}`, token)
  },

  createTemplate(values: SkillMutationValues, token: string) {
    return api.post<Skill>('/skills/', values, token)
  },

  createFromFiles(draft: SkillDraft, token: string) {
    const files = draft.files.filter((file) => file.content.length > 0)
    return api.post<Skill>('/skills/from-files', { files, is_public: draft.is_public }, token)
  },

  uploadZip(file: File, isPublic: boolean, token: string) {
    const formData = new FormData()
    formData.set('archive', file)
    formData.set('is_public', String(isPublic))
    return api.postForm<Skill>('/skills/upload', formData, token)
  },

  getFile(skillId: string, path: string, token: string) {
    return api.get<SkillFileContent>(`/skills/${encodeURIComponent(skillId)}/files/${encodePath(path)}`, token)
  },

  upsertFile(skillId: string, path: string, values: SkillFileContent, token: string) {
    return api.put<Skill>(`/skills/${encodeURIComponent(skillId)}/files/${encodePath(path)}`, {
      content: values.content,
      content_type: values.content_type,
    }, token)
  },

  deleteFile(skillId: string, path: string, token: string) {
    return api.delete<Skill>(`/skills/${encodeURIComponent(skillId)}/files/${encodePath(path)}`, token)
  },

  setVisibility(skillId: string, isPublic: boolean, token: string) {
    return api.patch<Skill>(`/skills/${encodeURIComponent(skillId)}/visibility`, { is_public: isPublic }, token)
  },

  remove(skillId: string, token: string) {
    return api.delete<void>(`/skills/${encodeURIComponent(skillId)}`, token)
  },
}
