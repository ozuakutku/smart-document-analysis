export type User = {
  id: number;
  email: string;
  role: "admin" | "user";
  created_at: string;
};

export type Doc = {
  id: number;
  owner_id: number;
  filename: string;
  content_type: string | null;
  status: string;
  chunk_count: number;
  created_at: string;
};

export type ChatResponse = {
  answer: string;
  sources: string[];
};
