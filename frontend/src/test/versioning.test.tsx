import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { AuthProvider } from "../contexts/AuthContext";

describe("DataGuard Phase 10 Versioning & Comparison", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("displays version history and runs side-by-side comparison", async () => {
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
      if (url.includes("/compare")) {
        return new Response(
          JSON.stringify({
            data: {
              comparison: {
                dataset_id: "ds-1",
                base_version: {
                  id: "v-1",
                  dataset_id: "ds-1",
                  version_number: 1,
                  original_filename: "sales_v1.csv",
                  file_format: "csv",
                  file_size_bytes: 100,
                  row_count: 10,
                  col_count: 2,
                  columns: [],
                  checksum_sha256: "a",
                  status: "ready",
                  error_message: null,
                  uploaded_at: null,
                },
                target_version: {
                  id: "v-2",
                  dataset_id: "ds-1",
                  version_number: 2,
                  original_filename: "sales_v2.csv",
                  file_format: "csv",
                  file_size_bytes: 150,
                  row_count: 15,
                  col_count: 3,
                  columns: [],
                  checksum_sha256: "b",
                  status: "ready",
                  error_message: null,
                  uploaded_at: null,
                },
                deltas: { row_count: 5, col_count: 1, file_size_bytes: 50, overall_score: -4.5 },
                quality: {
                  base: { overall_score: 90, classification: "Excellent" },
                  target: { overall_score: 85.5, classification: "Good" },
                  dimensions: {
                    completeness: { base: 95, target: 90, delta: -5 },
                  },
                },
                schema_diff: {
                  has_changes: true,
                  has_breaking_changes: false,
                  added_columns: [{ name: "promo", inferred_type: "string" }],
                  removed_columns: [],
                  type_changes: [],
                  nullability_shifts: [],
                  summary: "1 added",
                },
                issues: {
                  base_count: 0,
                  target_count: 1,
                  new_issues: [{ id: "i-1", title: "Schema changed", severity: "Medium" }],
                  resolved_issues: [],
                  persisting_count: 0,
                },
                anomalies: { base: {}, target: {}, base_total: 0, target_total: 2 },
              },
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/preview")) {
        return new Response(
          JSON.stringify({
            data: {
              dataset_id: "ds-1",
              version_id: "v-2",
              version_number: 2,
              columns: ["id"],
              rows: [{ _row_number: 1, id: 1 }],
              page: 1,
              per_page: 20,
              total_rows: 1,
              total_pages: 1,
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          data: {
            dataset: {
              id: "ds-1",
              name: "Sales",
              description: null,
              status: "active",
              current_version_id: "v-2",
              version_count: 2,
              latest_version: {
                id: "v-2",
                dataset_id: "ds-1",
                version_number: 2,
                original_filename: "sales_v2.csv",
                file_format: "csv",
                file_size_bytes: 150,
                row_count: 15,
                col_count: 3,
                columns: [],
                checksum_sha256: "b",
                status: "ready",
                error_message: null,
                uploaded_at: null,
              },
              versions: [
                {
                  id: "v-2",
                  dataset_id: "ds-1",
                  version_number: 2,
                  original_filename: "sales_v2.csv",
                  file_format: "csv",
                  file_size_bytes: 150,
                  row_count: 15,
                  col_count: 3,
                  columns: [],
                  checksum_sha256: "b",
                  status: "ready",
                  error_message: null,
                  uploaded_at: null,
                },
                {
                  id: "v-1",
                  dataset_id: "ds-1",
                  version_number: 1,
                  original_filename: "sales_v1.csv",
                  file_format: "csv",
                  file_size_bytes: 100,
                  row_count: 10,
                  col_count: 2,
                  columns: [],
                  checksum_sha256: "a",
                  status: "ready",
                  error_message: null,
                  uploaded_at: null,
                },
              ],
              created_at: null,
              updated_at: null,
            },
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    render(
      <MemoryRouter initialEntries={["/datasets/ds-1"]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Version History \(2\)/i)).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: /^Compare$/i }));
    expect(await screen.findByText(/Comparison: v1 → v2/i)).toBeInTheDocument();
    expect(screen.getByText(/1 added/i)).toBeInTheDocument();
  });
});
