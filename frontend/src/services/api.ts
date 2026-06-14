import { getSession } from "next-auth/react"

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"

async function getHeaders(isMultipart = false) {
  const session = await getSession()
  const token = (session as any)?.apiToken
  
  const headers: Record<string, string> = {}
  
  if (token) {
    headers["Authorization"] = `Bearer ${token}`
  }
  
  if (!isMultipart) {
    headers["Content-Type"] = "application/json"
  }
  
  return headers
}

export async function apiRequest<T = any>(
  endpoint: string,
  options: RequestInit = {},
  isMultipart = false
): Promise<T> {
  const headers = await getHeaders(isMultipart)
  const url = `${BASE_URL}${endpoint}`
  
  const config = {
    ...options,
    headers: {
      ...headers,
      ...(options.headers || {}),
    },
  }
  
  const response = await fetch(url, config)
  
  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(errorText || `Request failed with status ${response.status}`)
  }
  
  if (response.status === 204) {
    return {} as T
  }
  
  return response.json()
}

export const api = {
  get: <T = any>(endpoint: string, options: RequestInit = {}) =>
    apiRequest<T>(endpoint, { ...options, method: "GET" }),
    
  post: <T = any>(endpoint: string, body: any, options: RequestInit = {}) =>
    apiRequest<T>(endpoint, {
      ...options,
      method: "POST",
      body: JSON.stringify(body),
    }),
    
  postMultipart: <T = any>(endpoint: string, formData: FormData, options: RequestInit = {}) =>
    apiRequest<T>(
      endpoint,
      {
        ...options,
        method: "POST",
        body: formData,
      },
      true
    ),
}
