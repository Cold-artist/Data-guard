import { apiRequest } from "./client";
import type {
  AuthResponse,
  PasswordResetRequestResponse,
  User,
} from "../types/auth";

export const authApi = {
  register(payload: { email: string; password: string; full_name: string }) {
    return apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    });
  },

  login(payload: { email: string; password: string }) {
    return apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    });
  },

  logout() {
    return apiRequest<{ message: string }>("/auth/logout", {
      method: "POST",
      retryOnUnauthorized: false,
    });
  },

  me() {
    return apiRequest<{ user: User }>("/auth/me");
  },

  updateProfile(payload: { full_name: string }) {
    return apiRequest<{ user: User }>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  changePassword(payload: { current_password: string; new_password: string }) {
    return apiRequest<{ message: string }>("/auth/change-password", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  requestPasswordReset(email: string) {
    return apiRequest<PasswordResetRequestResponse>(
      "/auth/password-reset/request",
      {
        method: "POST",
        body: JSON.stringify({ email }),
        skipAuth: true,
      }
    );
  },

  confirmPasswordReset(payload: { token: string; new_password: string }) {
    return apiRequest<{ message: string }>("/auth/password-reset/confirm", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    });
  },
};
