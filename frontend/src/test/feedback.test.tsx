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

describe("DataGuard Phase 11 Feedback & Investigation Context", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
    (globalThis as unknown as { ResizeObserver: typeof ResizeObserverStub }).ResizeObserver =
      ResizeObserverStub;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders investigation context with root cause category and drift signal", async () => {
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
              title: "Range failed on amount",
              description: "Found 3 out of range values.",
              severity: "High",
              status: "Open",
              affected_count: 3,
              sample_values: [-5],
              evidence: { rule_type: "range", failure_pct: 15.0 },
              notes: null,
              detected_at: "2026-12-25T05:00:00+00:00",
              updated_at: "2026-12-25T05:00:00+00:00",
              suggested_steps: ["Check negative values."],
              investigation: {
                root_cause_category: "distribution_shift",
                magnitude: "3 affected (15.0% of checked values)",
                related_failed_rules: [],
                drift_signal: {
                  status: "Significant Drift",
                  psi: 0.42,
                  explanation: "Mean shifted sharply.",
                  assessed_at: "2026-12-25T05:00:00+00:00",
                },
              },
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

    expect(await screen.findByText(/Evidence-Based Investigation Context/i)).toBeInTheDocument();
    expect(screen.getByText(/distribution shift/i)).toBeInTheDocument();
    expect(screen.getByText(/PSI=0\.42/i)).toBeInTheDocument();
  });
});
