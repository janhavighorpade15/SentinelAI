import { apiClient } from '@/services/api/client'

function toWebSocketBase(baseUrl: string): string {
  if (baseUrl.startsWith('https://')) {
    return `wss://${baseUrl.slice('https://'.length)}`
  }
  if (baseUrl.startsWith('http://')) {
    return `ws://${baseUrl.slice('http://'.length)}`
  }
  return baseUrl
}

export function getAiChannelWebSocketUrl(channel: string, token: string): string {
  const base = toWebSocketBase(apiClient.defaults.baseURL ?? '')
  return `${base}/api/v1/ai/ws/${channel}?token=${encodeURIComponent(token)}`
}
