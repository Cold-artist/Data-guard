import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { tokenStorage } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { AuthProvider } from "../contexts/AuthContext";

describe("JWT auto-refresh on datasets API & Phase 5 Validation UI", () => {
  beforeEach(() => {
    localStorage.clear();
    tokenStorage.setTokens("expired-access", "valid-refresh");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("refreshes expired access token automatically on datasets.list()", async () => {
    let listAttempts = 0;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/auth/refresh")) {
        return new Response(
          JSON.stringify({
            data: { access_token: "fresh-access", token_type: "Bearer", expires_in: 900 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/datasets")) {
        listAttempts += 1;
        if (listAttempts === 1) {
          return new Response(
            JSON.stringify({ error: { code: "token_expired", message: "Token has expired." } }),
            { status: 401, headers: { "Content-Type": "application/json" } }
          );
        }
        return new Response(
          JSON.stringify({
            data: [],
            meta: { page: 1, per_page: 10, total: 0, total_pages: 0 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response("{}", { status: 404 });
    });

    const res = await datasetsApi.list({ page: 1, per_page: 10 });
    expect(res.meta.total).toBe(0);
    expect(listAttempts).toBe(2);
    expect(tokenStorage.getAccess()).toBe("fresh-access");
  });

  it("renders Validation Rules tab inside Quality page", async () => {
    tokenStorage.setTokens("acc-1", "ref-1");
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
            data: { computed: false, assessment: null, history: [] },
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
              latest_version: {
                id: "v-1",
                dataset_id: "ds-1",
                version_number: 1,
                original_filename: "orders.csv",
                file_format: "csv",
                file_size_bytes: 100,
                row_count: 10,
                col_count: 1,
                columns: [{ name: "amount", inferred_type: "float" }],
                checksum_sha256: "abc",
                status: "ready",
                error_message: null,
                uploaded_at: null,
              },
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

    expect(
      await screen.findByRole("button", { name: "Validation Rules" }, { timeout: 3000 })
    ).toBeInTheDocument();
  });
});
