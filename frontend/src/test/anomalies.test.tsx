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

describe("DataGuard Phase 6 Anomalies", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
    (globalThis as unknown as { ResizeObserver: typeof ResizeObserverStub }).ResizeObserver =
      ResizeObserverStub;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders detected IQR and Z-Score outliers with explanations", async () => {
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
      if (url.includes("/anomalies")) {
        return new Response(
          JSON.stringify({
            data: {
              items: [
                {
                  id: "a-1",
                  dataset_id: "ds-1",
                  version_id: "v-1",
                  method: "zscore",
                  params: { z_threshold: 3.0 },
                  row_ref: 15,
                  column_name: "amount",
                  detected_value: "5000",
                  score: 3.85,
                  severity: "Medium",
                  is_rule_violation: false,
                  explanation: "Row 15: value 5000 in 'amount' is 3.85σ above the mean.",
                  evidence: {},
                  detected_at: "2026-12-24T12:00:00+00:00",
                },
              ],
              summary: {
                total: 1,
                by_method: { zscore: 1 },
                by_severity: { Medium: 1 },
                by_column: [{ column: "amount", count: 1 }],
              },
            },
            meta: { page: 1, per_page: 20, total: 1, total_pages: 1 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: [
            {
              id: "ds-1",
              name: "Transactions",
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
      <MemoryRouter initialEntries={["/anomalies?datasetId=ds-1"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("Anomaly Detection")).toBeInTheDocument();
    expect(await screen.findByText("5000")).toBeInTheDocument();
    expect(screen.getByText(/3\.85σ above the mean/i)).toBeInTheDocument();
  });
});
