import type {
  ActivityItem,
  Book,
  DashboardSummary,
  LoanRecord,
  Member,
  MemberCirculation,
  PaginatedBooks,
} from "../types/library";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(
  /\/+$/,
  ""
);

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let code = "REQUEST_FAILED";
    let message = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (body?.detail?.message) {
        code = body.detail.code ?? code;
        message = body.detail.message;
      } else if (typeof body?.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body?.detail) && body.detail[0]?.msg) {
        message = body.detail[0].msg;
      }
    } catch {
      // Ignore JSON parse errors on non-JSON error responses.
    }
    throw new ApiError(response.status, code, message);
  }

  return (await response.json()) as T;
}

export const api = {
  health: () => request<{ status: string; service: string }>("/api/health"),

  dashboardSummary: () => request<DashboardSummary>("/api/dashboard/summary"),
  recentActivity: (limit = 10) =>
    request<ActivityItem[]>(`/api/dashboard/recent-activity?limit=${limit}`),

  listBooks: (params: {
    category?: string;
    availability?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.category) qs.set("category", params.category);
    if (params.availability) qs.set("availability", params.availability);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    return request<PaginatedBooks>(`/api/books?${qs.toString()}`);
  },

  getBook: (isbn: string) => request<Book>(`/api/books/${encodeURIComponent(isbn)}`),

  createBook: (payload: {
    isbn: string;
    title: string;
    author: string;
    year: number;
    category: string;
    total_copies: number;
  }) =>
    request<Book>("/api/books", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateBook: (
    isbn: string,
    payload: {
      title?: string;
      author?: string;
      year?: number;
      category?: string;
      total_copies?: number;
    }
  ) =>
    request<Book>(`/api/books/${encodeURIComponent(isbn)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteBook: (isbn: string) =>
    request<{ message: string }>(`/api/books/${encodeURIComponent(isbn)}`, {
      method: "DELETE",
    }),

  searchByIsbn: (value: string) =>
    request<Book>(`/api/books/search/isbn?value=${encodeURIComponent(value)}`),

  searchByTitle: (value: string) =>
    request<Book>(`/api/books/search/title?value=${encodeURIComponent(value)}`),

  searchByAuthor: (value: string) =>
    request<Book[]>(`/api/books/search/author?value=${encodeURIComponent(value)}`),

  listMembers: (search?: string) => {
    const qs = search ? `?search=${encodeURIComponent(search)}` : "";
    return request<Member[]>(`/api/members${qs}`);
  },

  getMember: (memberId: string) =>
    request<Member>(`/api/members/${encodeURIComponent(memberId)}`),

  createMember: (payload: {
    member_id: string;
    name: string;
    member_type: string;
  }) =>
    request<Member>("/api/members", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteMember: (memberId: string) =>
    request<{ message: string }>(`/api/members/${encodeURIComponent(memberId)}`, {
      method: "DELETE",
    }),

  borrowBook: (member_id: string, isbn: string) =>
    request<{ message: string; book: Book; member: Member }>(
      "/api/circulation/borrow",
      {
        method: "POST",
        body: JSON.stringify({ member_id, isbn }),
      }
    ),

  returnBook: (member_id: string, isbn: string) =>
    request<{ message: string; book: Book; member: Member }>(
      "/api/circulation/return",
      {
        method: "POST",
        body: JSON.stringify({ member_id, isbn }),
      }
    ),

  memberCirculation: (memberId: string) =>
    request<MemberCirculation>(
      `/api/circulation/member/${encodeURIComponent(memberId)}`
    ),

  activeLoans: () => request<LoanRecord[]>("/api/circulation/active"),

  reportSortedByIsbn: () => request<Book[]>("/api/reports/books/sorted-by-isbn"),
  reportAvailable: () => request<Book[]>("/api/reports/books/available"),
  reportByAuthor: (author: string) =>
    request<Book[]>(
      `/api/reports/books/by-author?author=${encodeURIComponent(author)}`
    ),
  reportMemberBorrowed: (memberId: string) =>
    request<Book[]>(
      `/api/reports/members/${encodeURIComponent(memberId)}/borrowed-books`
    ),
  reportOverdue: () => request<LoanRecord[]>("/api/reports/overdue"),

  seedDemo: () =>
    request<{
      books_added: number;
      members_added: number;
      total_books: number;
      total_members: number;
    }>("/api/demo/seed", { method: "POST" }),
};
