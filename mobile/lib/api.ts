/**
 * Thin client for api/main.py — the FastAPI wrapper around
 * streamlit_app/sap/*.py. One function per endpoint, same request/response
 * shapes as the backend. No business logic lives here.
 */
import * as storage from '@/lib/storage';
import {
  CancelledInvoice,
  CompletedInvoice,
  DispatchDetail,
  Invoice,
  LoginResponse,
  PendingInvoice,
  ReturnedInvoice,
} from '@/types/models';

const TOKEN_KEY = 'dis_session_token';

// Set EXPO_PUBLIC_API_URL in mobile/.env, e.g. http://192.168.1.50:8000
// (a phone can't resolve "localhost" as the dev machine's API server).
export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function getToken(): Promise<string | null> {
  return storage.getItem(TOKEN_KEY);
}

export async function setToken(token: string | null): Promise<void> {
  if (token) await storage.setItem(TOKEN_KEY, token);
  else await storage.deleteItem(TOKEN_KEY);
}

async function request<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const token = await getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(opts.headers as Record<string, string> | undefined),
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, { ...opts, headers });
  } catch {
    throw new ApiError('Cannot reach the DIS API. Check your network connection.', 0);
  }

  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(body?.detail ?? `Request failed (HTTP ${res.status})`, res.status);
  }
  return body as T;
}

// ── Auth ─────────────────────────────────────────────────────────────────

export function sendOtp(email: string): Promise<{ sent: boolean }> {
  return request('/auth/otp', { method: 'POST', body: JSON.stringify({ email }) });
}

export function login(email: string, otp: string): Promise<LoginResponse> {
  return request('/auth/login', { method: 'POST', body: JSON.stringify({ email, otp }) });
}

// ── Invoice status caches ───────────────────────────────────────────────

export const getPending = () => request<PendingInvoice[]>('/invoices/pending');
export const getDispatched = () => request<DispatchDetail[]>('/invoices/dispatched');
export const getCompleted = () => request<CompletedInvoice[]>('/invoices/completed');
export const getReturned = () => request<ReturnedInvoice[]>('/invoices/returned');
export const getCancelled = () => request<CancelledInvoice[]>('/invoices/cancelled');
export const refreshInvoices = () => request<Invoice[]>('/invoices/refresh');

// ── Actions (depot role only — server enforces via require_depot_role) ──

export interface DispatchPayload {
  invoice_no: string;
  werks: string;
  row_data: object;
  dispatch_date: string;
  lr_no: string;
  vehicle_no: string;
  vehicle_type: string;
  transporter: string;
  cases: number;
}
export const postDispatch = (body: DispatchPayload) =>
  request<{ ok: true }>('/actions/dispatch', { method: 'POST', body: JSON.stringify(body) });

export interface CompletePayload {
  invoice_no: string;
  werks: string;
  row_data: object;
  actual_delivery_date: string;
}
export const postComplete = (body: CompletePayload) =>
  request<{ ok: true }>('/actions/complete', { method: 'POST', body: JSON.stringify(body) });

export interface ReturnPayload {
  invoice_no: string;
  werks: string;
  row_data: object;
  receiving_date: string;
  cancel_reason: string;
}
export const postReturn = (body: ReturnPayload) =>
  request<{ ok: true }>('/actions/return', { method: 'POST', body: JSON.stringify(body) });

export interface CancelPayload {
  invoice_no: string;
  werks: string;
  row_data: object;
  cancel_date: string;
  cancel_reason: string;
}
export const postCancel = (body: CancelPayload) =>
  request<{ ok: true }>('/actions/cancel', { method: 'POST', body: JSON.stringify(body) });

// ── Lookups ──────────────────────────────────────────────────────────────

export const getTransporters = (routeCode: string) =>
  request<string[]>(`/transport?route_code=${encodeURIComponent(routeCode)}`);

export const getRetVal = (creditNote: string) =>
  request<{ ret_val: string }>(`/credit/${encodeURIComponent(creditNote)}`).then((r) => r.ret_val);
