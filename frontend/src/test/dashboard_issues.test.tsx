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

describe("DataGuard Phase 7 Dashboard & Issues", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
    (globalThis as unknown as { ResizeObserver: typeof ResizeObserverStub }).ResizeObserver =
      ResizeObserverStub;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders live dashboard KPIs and recent activity", async () => {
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
      if (url.includes("/dashboard/summary")) {
        return new Response(
          JSON.stringify({
            data: {
              kpis: {
                total_datasets: 2,
                total_records: 500,
                average_quality_score: 88.5,
                open_issues_count: 3,
                critical_high_issues_count: 1,
                total_anomalies: 7,
              },
              quality_trends: [
                {
                  id: "qa-1",
                  dataset_id: "ds-1",
                  dataset_name: "Orders",
                  overall_score: 88.5,
                  classification: "Good",
                  created_at: "2026-12-24T12:00:00+00:00",
                },
              ],
              issues_by_severity: { Critical: 0, High: 1, Medium: 2, Low: 0 },
              issues_by_status: { Open: 3, Investigating: 0, Resolved: 0, Ignored: 0 },
              anomalies_by_method: { iqr: 4, zscore: 3 },
              recent_activity: [
                {
                  type: "quality_assessed",
                  id: "qa-1",
                  dataset_id: "ds-1",
                  title: "Quality scored Orders: 88.5",
                  detail: "Good",
                  timestamp: "2026-12-24T12:00:00+00:00",
                  link: "/quality?datasetId=ds-1",
                },
              ],
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: [],
          meta: { page: 1, per_page: 100, total: 0, total_pages: 0 },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    render(
      <MemoryRouter initialEntries={["/"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("88.5")).toBeInTheDocument();
    expect(screen.getByText(/Quality scored Orders: 88\.5/i)).toBeInTheDocument();
    expect(screen.getByText("500 total records")).toBeInTheDocument();
  });

  it("renders issue detail with evidence and suggested steps", async () => {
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
      return new Response(
        JSON.stringify({
          data: {
            issue: {
              id: "iss-1",
              dataset_id: "ds-1",
              dataset_name: "Orders",
              version_id: "v-1",
              rule_id: "r-1",
              column_name: "amount",
              category: "rule_violation",
              title: "Not Null failed on amount",
              description: "Found 2 null values.",
              severity: "High",
              status: "Open",
              affected_count: 2,
              sample_values: [null],
              evidence: { rule_type: "not_null", failure_pct: 10.0 },
              notes: null,
              detected_at: "2026-12-24T12:00:00+00:00",
              updated_at: "2026-12-24T12:00:00+00:00",
              suggested_steps: ["Inspect rows with missing values in 'amount'."],
            },
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    render(
      <MemoryRouter initialEntries={["/issues/iss-1"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("Not Null failed on amount")).toBeInTheDocument();
    expect(screen.getByText(/Inspect rows with missing values/i)).toBeInTheDocument();
  });
});
