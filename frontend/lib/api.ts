import { ChatResponse, Doc, User } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

async function apiFetch<T>(path: string, init?: RequestInit, token?: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let message = "Beklenmeyen bir hata oluştu";
    try {
      const payload = await res.json();
      message = payload.detail ?? message;
    } catch {
      // ignore parse errors
    }
    throw new Error(message);
  }

  return res.json();
}

export async function login(email: string, password: string) {
  return apiFetch<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function register(email: string, password: string) {
  return apiFetch<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function me(token: string) {
  return apiFetch<User>("/auth/me", undefined, token);
}

export async function listDocuments(token: string) {
  return apiFetch<Doc[]>("/documents", undefined, token);
}

export async function uploadDocument(token: string, file: File) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/documents/upload`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  if (!res.ok) {
    let message = "Dosya yükleme başarısız";
    try {
      const payload = await res.json();
      message = payload.detail ?? message;
    } catch {
      // ignore parse errors
    }
    throw new Error(message);
  }

  return res.json() as Promise<Doc>;
}

export async function askQuestion(token: string, question: string, documentIds: number[]) {
  return apiFetch<ChatResponse>("/chat/ask", {
    method: "POST",
    body: JSON.stringify({ question, document_ids: documentIds }),
  }, token);
}

export async function listUsers(token: string) {
  return apiFetch<User[]>("/admin/users", undefined, token);
}

export async function listAllDocuments(token: string) {
  return apiFetch<Doc[]>("/admin/documents", undefined, token);
}
