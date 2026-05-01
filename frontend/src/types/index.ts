export type Role = "admin" | "walker";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  phone: string | null;
}

export interface Walker {
  id: number;
  user_id: number;
  display_name: string;
  color: string;
  weekly_schedule: Record<string, { start: string; end: string }>;
  zones: string[];
  daily_capacity: number;
  hourly_rate: number;
  rating: number;
  active: boolean;
}

export interface Customer {
  id: number;
  name: string;
  phone: string | null;
  email: string | null;
  address: string | null;
  apt: string | null;
  zone: string | null;
  notes: string | null;
  payment_method_default: string;
  stripe_customer_id?: string | null;
}

export interface Dog {
  id: number;
  customer_id: number;
  name: string;
  breed: string | null;
  age: number | null;
  notes: string | null;
  photo_url: string | null;
  behavior_flags: string[];
}

export type WalkStatus =
  | "draft"
  | "scheduled"
  | "en_route"
  | "in_progress"
  | "completed"
  | "cancelled"
  | "problem";

export type PaymentStatus = "unpaid" | "pending" | "paid" | "refunded";

export interface Walk {
  id: number;
  customer_id: number;
  dog_id: number;
  walker_id: number | null;
  scheduled_start: string;
  duration_min: number;
  service_type: string;
  status: WalkStatus;
  price: number;
  payment_method: string;
  payment_status: PaymentStatus;
  notes: string | null;
  walker_notes: string | null;
  ai_summary: string | null;
  photo_urls: string[];
  route_order: number | null;
  started_at: string | null;
  completed_at: string | null;
  google_calendar_event_id: string | null;
  dog_name: string | null;
  customer_name: string | null;
  walker_name: string | null;
  address: string | null;
  apt: string | null;
}

export interface AssignmentSuggestion {
  walker_id: number;
  walker_name: string;
  score: number;
  reasons: string[];
}

export interface ParsedBooking {
  dog_name: string | null;
  customer_name: string | null;
  walker_name: string | null;
  when: string | null;
  duration_min: number | null;
  service_type: string;
  notes: string | null;
  confidence: number;
  raw: string;
}

export interface OutstandingRow {
  customer_id: number;
  customer_name: string;
  walk_id: number;
  dog_name: string;
  amount: number;
  method: string;
  days_overdue: number;
  walk_completed_at: string | null;
}

export interface DashboardKpis {
  walks_today: number;
  completed_today: number;
  walkers_on_duty: number;
  revenue_today: number;
  unpaid_count: number;
  unpaid_amount: number;
  unassigned_today: number;
}

export interface SettingsResp {
  business: { name: string; phone: string; email: string };
  adapters: Record<string, "mock" | "real">;
  integrations_configured: Record<string, boolean>;
  timezone: string;
}
