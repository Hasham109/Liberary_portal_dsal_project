export interface Book {
  isbn: string;
  title: string;
  author: string;
  year: number;
  category: string;
  total_copies: number;
  available_copies: number;
}

export interface Member {
  member_id: string;
  name: string;
  member_type: string;
  borrowed_books: string[];
  borrowed_count: number;
}

export interface LoanRecord {
  loan_id: number;
  member_id: string;
  member_name?: string;
  isbn: string;
  title?: string;
  book_title?: string;
  borrowed_at: string;
  due_at: string;
  returned_at?: string | null;
}

export interface ActivityItem {
  activity_id: number;
  action_type: string;
  description: string;
  member_id: string | null;
  isbn: string | null;
  created_at: string;
}

export interface DashboardSummary {
  unique_books: number;
  max_books: number;
  total_copies: number;
  available_copies: number;
  borrowed_copies: number;
  registered_members: number;
  max_members: number;
  low_stock_threshold: number;
  low_stock_count: number;
  out_of_stock_count: number;
  low_stock_books: Book[];
  out_of_stock_books: Book[];
  category_distribution: { category: string; count: number }[];
  active_loans_count: number;
}

export interface PaginatedBooks {
  items: Book[];
  total: number;
  page: number;
  page_size: number;
}

export interface MemberCirculation {
  member: Member;
  max_borrowed: number;
  borrowed_books: Book[];
  loan_history: LoanRecord[];
}
