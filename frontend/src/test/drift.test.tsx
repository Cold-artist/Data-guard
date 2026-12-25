import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { AuthProvider } from "../contexts/AuthContext";

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

describe("DataGuard Phase 9 Drift & Schema Monitoring", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
    (globalThis as unknown as { ResizeObserver: typeof ResizeObserverStub }).ResizeObserver =
      ResizeObserverStub;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders drift status, schema changes, and column metrics", async () => {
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
      if (url.includes("/drift/history")) {
        return new Response(
          JSON.stringify({
            data: {
              items: [
                {
                  id: "dr-1",
                  dataset_id: "ds-2",
                  reference_dataset_id: "ds-1",
                  reference_dataset_name: "Jan",
                  current_dataset_name: "Feb",
                  reference_version_id: "v-1",
                  current_version_id: "v-2",
                  overall_status: "Significant Drift",
                  evaluated_columns_count: 1,
                  drifted_columns_count: 1,
                  schema_diff: {
                    has_changes: true,
                    has_breaking_changes: true,
                    added_columns: [{ name: "promo", inferred_type: "string" }],
                    removed_columns: [],
                    type_changes: [{ column: "id", from_type: "integer", to_type: "string" }],
                    nullability_shifts: [],
                    summary: "1 added, 1 type change(s)",
                  },
                  columns: [
                    {
                      column: "amount",
                      data_type: "numeric",
                      status: "Significant Drift",
                      psi: 0.4521,
                      js_divergence: 0.2412,
                      ks_stat: 0.62,
                      chi2_stat: null,
                      p_value: 0.0001,
                      distribution: [
                        { label: "0–100", reference_pct: 80, current_pct: 20 },
                        { label: "100–200", reference_pct: 20, current_pct: 80 },
                      ],
                      explanation: "Significant Drift: PSI=0.4521, KS=0.62.",
                    },
                  ],
                  created_at: "2026-12-25T05:00:00+00:00",
                },
              ],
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
              name: "Jan",
              description: null,
              status: "active",
              current_version_id: "v-1",
              version_count: 1,
              latest_version: null,
              created_at: null,
              updated_at: null,
            },
            {
              id: "ds-2",
              name: "Feb",
              description: null,
              status: "active",
              current_version_id: "v-2",
              version_count: 1,
              latest_version: null,
              created_at: null,
              updated_at: null,
            },
          ],
          meta: { page: 1, per_page: 100, total: 2, total_pages: 1 },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    render(
      <MemoryRouter initialEntries={["/drift"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("Drift & Schema Monitoring")).toBeInTheDocument();
    expect(await screen.findByText("Breaking Changes")).toBeInTheDocument();
    expect(screen.getByText("0.4521")).toBeInTheDocument();
    expect(screen.getByText(/promo \(string\)/i)).toBeInTheDocument();
  });
});
