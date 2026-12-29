import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { AuthProvider } from "../contexts/AuthContext";

function renderApp(initialRoute = "/") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("DataGuard Phase 1 Auth & Routing", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated users from protected routes to login", async () => {
    renderApp("/");
    expect(
      await screen.findByRole("button", { name: /sign in/i })
    ).toBeInTheDocument();
  });

  it("logs in a user and renders overview with real user info", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/dashboard/summary")) {
        return new Response(
          JSON.stringify({
            data: {
              kpis: {
                total_datasets: 0,
                total_records: 0,
                average_quality_score: null,
                open_issues_count: 0,
                critical_high_issues_count: 0,
                total_anomalies: 0,
              },
              quality_trends: [],
              issues_by_severity: { Critical: 0, High: 0, Medium: 0, Low: 0 },
              issues_by_status: { Open: 0, Investigating: 0, Resolved: 0, Ignored: 0 },
              anomalies_by_method: {},
              recent_activity: [],
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/datasets")) {
        return new Response(
          JSON.stringify({ data: [], meta: { page: 1, per_page: 1, total: 0, total_pages: 0 } }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: {
            user: {
              id: "u-1",
              email: "jane@example.com",
              full_name: "Jane Doe",
              role: "user",
              is_active: true,
              created_at: null,
              updated_at: null,
            },
            access_token: "acc-123",
            refresh_token: "ref-456",
            token_type: "Bearer",
            expires_in: 900,
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    renderApp("/login");
    const user = userEvent.setup();

    await user.type(screen.getByLabelText(/email address/i), "jane@example.com");
    await user.type(screen.getByLabelText(/password/i), "Password123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText(/welcome, jane doe/i)).toBeInTheDocument();
    expect(tokenStorage.getAccess()).toBe("acc-123");
    expect(tokenStorage.getRefresh()).toBe("ref-456");
    expect(fetchMock).toHaveBeenCalled();
  });

  it("shows server error on invalid login credentials", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: "invalid_credentials",
            message: "Invalid email or password.",
          },
        }),
        { status: 401, headers: { "Content-Type": "application/json" } }
      )
    );

    renderApp("/login");
    const user = userEvent.setup();

    await user.type(screen.getByLabelText(/email address/i), "jane@example.com");
    await user.type(screen.getByLabelText(/password/i), "WrongPass1");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Invalid email or password."
    );
  });

  it("registers a user and navigates to overview", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/dashboard/summary")) {
        return new Response(
          JSON.stringify({
            data: {
              kpis: {
                total_datasets: 0,
                total_records: 0,
                average_quality_score: null,
                open_issues_count: 0,
                critical_high_issues_count: 0,
                total_anomalies: 0,
              },
              quality_trends: [],
              issues_by_severity: { Critical: 0, High: 0, Medium: 0, Low: 0 },
              issues_by_status: { Open: 0, Investigating: 0, Resolved: 0, Ignored: 0 },
              anomalies_by_method: {},
              recent_activity: [],
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/datasets")) {
        return new Response(
          JSON.stringify({ data: [], meta: { page: 1, per_page: 1, total: 0, total_pages: 0 } }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: {
            user: {
              id: "u-2",
              email: "new@example.com",
              full_name: "New Analyst",
              role: "user",
              is_active: true,
              created_at: null,
              updated_at: null,
            },
            access_token: "acc-new",
            refresh_token: "ref-new",
            token_type: "Bearer",
            expires_in: 900,
          },
        }),
        { status: 201, headers: { "Content-Type": "application/json" } }
      );
    });

    renderApp("/register");
    const user = userEvent.setup();

    await user.type(screen.getByLabelText(/full name/i), "New Analyst");
    await user.type(screen.getByLabelText(/email address/i), "new@example.com");
    await user.type(screen.getByLabelText(/password/i), "Password123");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => {
      expect(screen.getByText(/welcome, new analyst/i)).toBeInTheDocument();
    });
  });

  it("updates profile on settings page for authenticated user", async () => {
    tokenStorage.setTokens("acc-1", "ref-1");

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("/notifications")) {
        return new Response(
          JSON.stringify({ data: { items: [], unread_count: 0 } }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (init?.method === "PATCH") {
        return new Response(
          JSON.stringify({
            data: {
              user: {
                id: "u-1",
                email: "jane@example.com",
                full_name: "Jane Updated",
                role: "user",
                is_active: true,
                created_at: null,
                updated_at: null,
              },
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: {
            user: {
              id: "u-1",
              email: "jane@example.com",
              full_name: "Jane Doe",
              role: "user",
              is_active: true,
              created_at: null,
              updated_at: null,
            },
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    renderApp("/settings");
    const nameInput = await screen.findByLabelText(/full name/i);
    const user = userEvent.setup();

    await user.clear(nameInput);
    await user.type(nameInput, "Jane Updated");
    await user.click(screen.getByRole("button", { name: /save profile/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Profile updated successfully."
    );
  });
});
