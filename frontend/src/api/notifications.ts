import { apiRequest } from "./client";

export interface NotificationItem {
  id: string;
  dataset_id: string | null;
  type: string;
  severity: string;
  title: string;
  message: string;
  link: string | null;
  is_read: boolean;
  created_at: string | null;
}

export const notificationsApi = {
  list() {
    return apiRequest<{ items: NotificationItem[]; unread_count: number }>(
      "/notifications"
    );
  },

  markRead(id: string) {
    return apiRequest<{ notification: NotificationItem }>(
      `/notifications/${id}/read`,
      { method: "POST" }
    );
  },

  markAllRead() {
    return apiRequest<{ updated_count: number }>("/notifications/read-all", {
      method: "POST",
    });
  },
};
