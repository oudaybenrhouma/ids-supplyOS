/**
 * Notifications API endpoints.
 */
import { apiGet, apiPost } from "@/lib/api/client";

export interface Notification {
  id: string;
  user_id: string;
  organization_id: string;
  notification_type: string;
  title: string;
  body: string | null;
  action_url: string | null;
  entity_type: string | null;
  entity_id: string | null;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

export interface PaginatedNotifications {
  items: Notification[];
  page: number;
  page_size: number;
  total: number;
}

export const notificationsApi = {
  list: (params?: { page?: number; page_size?: number; unread_only?: boolean }) =>
    apiGet<PaginatedNotifications>("/notifications", { params }),

  unreadCount: () =>
    apiGet<{ unread_count: number }>("/notifications/unread-count"),

  markRead: (id: string) =>
    apiPost<{ id: string; is_read: boolean; message: string }>(
      `/notifications/${id}/read`
    ),

  markAllRead: () =>
    apiPost<{ updated_count: number; message: string }>("/notifications/read-all"),
};
