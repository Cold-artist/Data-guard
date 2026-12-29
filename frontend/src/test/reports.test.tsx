import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { AuthProvider } from "../contexts/AuthContext";

describe("DataGuard Phase 12 Reports", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders report summary and PDF/CSV/JSON download actions", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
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
      }
      if (url.includes("/notifications")) {
        return new Response(
          JSON.stringify({ data: { items: [], unread_count: 0 } }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/reports/ds-1")) {
        return new Response(
          JSON.stringify({
            data: {
              report: {
                generated_at: "2026-12-29T07:00:00+00:00",
                dataset: {
                  id: "ds-1",
                  name: "Sales Demo",
                  description: null,
                  version_number: 1,
                  original_filename: "sales.csv",
                  file_format: "csv",
                  row_count: 40,
                  col_count: 5,
                  file_size_bytes: 1024,
                },
                profile: null,
                quality_assessment: {
                  overall_score: 91.5,
                  classification: "Excellent",
                  available_dimensions_count: 4,
                  dimensions: {},
                },
                issues: [],
                anomalies: [],
                drift: null,
                recommendations: ["Continue scheduled checks."],
              },
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: [
            {
              id: "ds-1",
              name: "Sales Demo",
              description: null,
              status: "active",
              current_version_id: "v-1",
              version_count: 1,
              latest_version: null,
              created_at: null,
              updated_at: null,
            },
          ],
          meta: { page: 1, per_page: 100, total: 1, total_pages: 1 },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    render(
      <MemoryRouter initialEntries={["/reports"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("91.5")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /pdf/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /csv/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /json/i })).toBeInTheDocument();
    expect(screen.getByText("Continue scheduled checks.")).toBeInTheDocument();
  });
});
