import { api, clearAuthSession, setAuthSession } from '../lib/api'
import type { MessageResponse, TokenResponse, User } from '../types/api'

export const authService = {
  async login(identifier: string, password: string): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/auth/login/json', {
      identifier: identifier.trim(),
      password,
    })
    setAuthSession(data)
    return data
  },

  async me(): Promise<User> {
    const { data } = await api.get<User>('/auth/me')
    sessionStorage.setItem('sf_user', JSON.stringify(data))
    return data
  },

  async changePassword(currentPassword: string, newPassword: string): Promise<MessageResponse> {
    const { data } = await api.post<MessageResponse>('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    })
    return data
  },

  logout(): void {
    clearAuthSession()
  },
}
