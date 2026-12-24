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

describe("DataGuard Phase 4 Quality Scoring", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
    (globalThis as unknown as { ResizeObserver: typeof ResizeObserverStub }).ResizeObserver =
      ResizeObserverStub;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders quality score, classification, and unavailable dimension honestly", async () => {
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
      if (url.includes("/quality")) {
        return new Response(
          JSON.stringify({
            data: {
              computed: true,
              assessment: {
                id: "qa-1",
                dataset_id: "ds-1",
                version_id: "v-1",
                overall_score: 84.5,
                classification: "Good",
                available_dimensions_count: 4,
                dimensions: {
                  completeness: { available: true, score: 92.0, reason: "Non-null %", details: {} },
                  uniqueness: { available: true, score: 90.0, reason: "Unique rows %", details: {} },
                  validity: { available: true, score: 80.0, reason: "Valid checks", details: {} },
                  consistency: { available: true, score: 76.0, reason: "Format checks", details: {} },
                  timeliness: {
                    available: false,
                    score: null,
                    reason: "No datetime column detected.",
                    details: {},
                  },
                },
                weights: { completeness: 1, uniqueness: 1, validity: 1, consistency: 1, timeliness: 1 },
                config: { accuracy_note: "Accuracy is not scored without reference data." },
                created_at: "2026-12-24T11:30:00+00:00",
              },
              history: [
                {
                  id: "qa-1",
                  overall_score: 84.5,
                  classification: "Good",
                  available_dimensions_count: 4,
                  created_at: "2026-12-24T11:30:00+00:00",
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
      <MemoryRouter initialEntries={["/quality?datasetId=ds-1"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("84.5")).toBeInTheDocument();
    expect(screen.getByText("Good")).toBeInTheDocument();
    expect(screen.getByText("Unavailable")).toBeInTheDocument();
    expect(screen.getByText(/4 of 5 available dimensions/i)).toBeInTheDocument();
  });
});
