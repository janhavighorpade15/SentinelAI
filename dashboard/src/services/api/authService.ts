import { apiClient } from '@/services/api/client'
import type { AuthResponse, AuthTokenPair, LoginRequest, RefreshRequest, UserRead } from '@/types/api'

const AUTH_PREFIX = '/api/v1/auth'

export interface AuthService {
  login(payload: LoginRequest): Promise<AuthResponse>
  refresh(payload: RefreshRequest): Promise<AuthTokenPair>
  logout(accessToken?: string, refreshToken?: string): Promise<void>
  me(): Promise<UserRead>
}

export const authService: AuthService = {
  async login(payload) {
    const { data } = await apiClient.post<AuthResponse>(`${AUTH_PREFIX}/login`, payload)
    return data
  },
  async refresh(payload) {
    const { data } = await apiClient.post<AuthTokenPair>(`${AUTH_PREFIX}/refresh`, payload)
    return data
  },
  async logout(accessToken, refreshToken) {
    await apiClient.post(`${AUTH_PREFIX}/logout`, {
      access_token: accessToken,
      refresh_token: refreshToken,
    })
  },
  async me() {
    const { data } = await apiClient.get<UserRead>(`${AUTH_PREFIX}/me`)
    return data
  },
}
