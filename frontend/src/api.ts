import type {
  AuthResponse,
  Ball,
  ChatMessage,
  LeaderboardEntry,
  Match,
  User,
} from './types';

export const API_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof payload.detail === 'string' ? payload.detail : `Request failed (${response.status})`;
    throw new Error(detail);
  }
  return payload as T;
}

export const api = {
  signup: (body: { email: string; password: string; name: string }) =>
    request<AuthResponse>('/api/auth/signup', { method: 'POST', body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    request<AuthResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify(body) }),
  me: (token: string) => request<User>('/api/auth/me', {}, token),
  matches: () => request<Match[]>('/api/matches'),
  balls: (matchId: string, since = 0, limit = 50) =>
    request<{ balls: Ball[] }>(`/api/matches/${matchId}/balls?since=${since}&limit=${limit}`),
  leaderboard: (matchId: string) =>
    request<{ leaderboard: LeaderboardEntry[] }>(`/api/matches/${matchId}/leaderboard`),
  chatHistory: (matchId: string) =>
    request<{ messages: ChatMessage[] }>(`/api/matches/${matchId}/chat?limit=40`),
  predict: (matchId: string, body: { innings: number; over: number; bucket: string }, token: string) =>
    request<{ prediction: unknown }>(`/api/matches/${matchId}/predictions`, {
      method: 'POST', body: JSON.stringify(body),
    }, token),
  sendChat: (matchId: string, text: string, token: string) =>
    request<{ message: ChatMessage }>(`/api/matches/${matchId}/chat`, {
      method: 'POST', body: JSON.stringify({ text }),
    }, token),
  ask: (matchId: string, question: string) =>
    request<{ answer: string }>(`/api/matches/${matchId}/ask`, {
      method: 'POST', body: JSON.stringify({ question }),
    }),
  simulate: (matchId: string, token: string) =>
    request<{ ball: Ball }>(`/api/matches/${matchId}/simulate`, { method: 'POST' }, token),
};
