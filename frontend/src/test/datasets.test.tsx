import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { AuthProvider } from "../contexts/AuthContext";

function renderApp(initialRoute = "/datasets") {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("DataGuard Phase 2 Datasets", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("acc-1", "ref-1");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders uploaded datasets from the API", async () => {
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
          data: [
            {
              id: "ds-1",
              name: "Sales Q4",
              description: "Quarterly orders",
              status: "active",
              current_version_id: "v-1",
              version_count: 1,
              latest_version: {
                id: "v-1",
                dataset_id: "ds-1",
                version_number: 1,
                original_filename: "sales_q4.csv",
                file_format: "csv",
                file_size_bytes: 2048,
                row_count: 150,
                col_count: 6,
                columns: [{ name: "order_id", inferred_type: "integer" }],
                checksum_sha256: "abc",
                status: "ready",
                error_message: null,
                uploaded_at: "2026-12-24T10:00:00+00:00",
              },
              created_at: "2026-12-24T10:00:00+00:00",
              updated_at: "2026-12-24T10:00:00+00:00",
            },
          ],
          meta: { page: 1, per_page: 10, total: 1, total_pages: 1 },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    renderApp("/datasets");
    expect(await screen.findByText("Sales Q4")).toBeInTheDocument();
    expect(screen.getByText("150")).toBeInTheDocument();
    expect(screen.getByText("2.0 KB")).toBeInTheDocument();
  });

  it("renders dataset detail schema and preview rows", async () => {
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
      if (url.includes("/preview")) {
        return new Response(
          JSON.stringify({
            data: {
              dataset_id: "ds-1",
              version_id: "v-1",
              version_number: 1,
              columns: ["city", "revenue"],
              rows: [{ _row_number: 1, city: "Pune", revenue: 1200.5 }],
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
              name: "Regional Sales",
              description: "India cities",
              status: "active",
              current_version_id: "v-1",
              version_count: 1,
              latest_version: {
                id: "v-1",
                dataset_id: "ds-1",
                version_number: 1,
                original_filename: "regional.csv",
                file_format: "csv",
                file_size_bytes: 512,
                row_count: 1,
                col_count: 2,
                columns: [
                  { name: "city", inferred_type: "string" },
                  { name: "revenue", inferred_type: "float" },
                ],
                checksum_sha256: "xyz",
                status: "ready",
                error_message: null,
                uploaded_at: "2026-12-24T10:00:00+00:00",
              },
              created_at: "2026-12-24T10:00:00+00:00",
              updated_at: "2026-12-24T10:00:00+00:00",
            },
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });

    renderApp("/datasets/ds-1");
    expect(await screen.findByText("Regional Sales")).toBeInTheDocument();
    expect(await screen.findByText("Pune")).toBeInTheDocument();
    expect(screen.getByText("1200.5")).toBeInTheDocument();
  });
});
