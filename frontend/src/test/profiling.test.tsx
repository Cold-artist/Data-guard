import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { AuthProvider } from "../contexts/AuthContext";

// Minimal ResizeObserver polyfill for Recharts ResponsiveContainer in jsdom
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

describe("DataGuard Phase 3 Profiling", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
    (globalThis as unknown as { ResizeObserver: typeof ResizeObserverStub }).ResizeObserver =
      ResizeObserverStub;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders computed overview and column statistics", async () => {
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
      if (url.includes("/profile")) {
        return new Response(
          JSON.stringify({
            data: {
              computed: true,
              overview: {
                id: "p-1",
                dataset_id: "ds-1",
                version_id: "v-1",
                row_count: 100,
                col_count: 2,
                memory_bytes: 4096,
                duplicate_row_count: 3,
                duplicate_row_pct: 3.0,
                total_cells: 200,
                missing_cell_count: 5,
                missing_cell_pct: 2.5,
                type_breakdown: { float: 1, string: 1 },
                computed_at: "2026-12-24T11:00:00+00:00",
              },
              columns: [
                {
                  id: "c-1",
                  version_id: "v-1",
                  name: "revenue",
                  position: 0,
                  inferred_type: "float",
                  non_null_count: 95,
                  missing_count: 5,
                  missing_pct: 5.0,
                  unique_count: 80,
                  cardinality_ratio: 0.84,
                  completeness_pct: 95.0,
                  uniqueness_pct: 84.21,
                  importance_weight: 1.0,
                  stats: {
                    mean: 120.5,
                    median: 110.0,
                    std: 30.2,
                    min: 10.0,
                    max: 250.0,
                    q25: 90.0,
                    q75: 150.0,
                    iqr: 60.0,
                    zeros_count: 0,
                    negatives_count: 0,
                    histogram: [{ label: "10–130", start: 10, end: 130, count: 55 }],
                    sample_values: [100.5, 120.0],
                  },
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
              name: "Orders",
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
      <MemoryRouter initialEntries={["/profiling?datasetId=ds-1"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("Data Profiling")).toBeInTheDocument();
    expect(await screen.findByText("4.0 KB")).toBeInTheDocument();
    expect(screen.getAllByText("revenue").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("120.5")).toBeInTheDocument();
  });
});
