import { useState, type FormEvent } from "react";
import { authApi } from "../api/auth";
import { ApiClientError } from "../api/client";
import { InlineAlert } from "../components/States";
import { useAuth } from "../contexts/AuthContext";

export function SettingsPage() {
  const { user, setUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [profileStatus, setProfileStatus] = useState<{
    variant: "success" | "error";
    message: string;
  } | null>(null);
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [passwordStatus, setPasswordStatus] = useState<{
    variant: "success" | "error";
    message: string;
  } | null>(null);
  const [savingPassword, setSavingPassword] = useState(false);

  const handleProfileSave = async (e: FormEvent) => {
    e.preventDefault();
    setProfileStatus(null);
    setSavingProfile(true);
    try {
      const { user: updated } = await authApi.updateProfile({
        full_name: fullName.trim(),
      });
      setUser(updated);
      setProfileStatus({
        variant: "success",
        message: "Profile updated successfully.",
      });
    } catch (err) {
      setProfileStatus({
        variant: "error",
        message:
          err instanceof ApiClientError
            ? err.message
            : "Failed to update profile.",
      });
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordSave = async (e: FormEvent) => {
    e.preventDefault();
    setPasswordStatus(null);
    setSavingPassword(true);
    try {
      await authApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setPasswordStatus({
        variant: "success",
        message: "Password updated successfully.",
      });
    } catch (err) {
      setPasswordStatus({
        variant: "error",
        message:
          err instanceof ApiClientError
            ? err.message
            : "Failed to update password.",
      });
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings</h1>
        <p className="text-sm text-slate-500">
          Manage your account profile and security credentials.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-semibold text-slate-900">Profile</h2>
          <p className="mt-1 text-sm text-slate-500">
            Update your display name. Email is used as your unique sign-in ID.
          </p>

          <form onSubmit={handleProfileSave} className="mt-5 space-y-4">
            {profileStatus && (
              <InlineAlert
                variant={profileStatus.variant}
                message={profileStatus.message}
              />
            )}

            <div>
              <label
                htmlFor="settings-email"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Email
              </label>
              <input
                id="settings-email"
                type="email"
                disabled
                value={user?.email ?? ""}
                className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500"
              />
            </div>

            <div>
              <label
                htmlFor="settings-name"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Full name
              </label>
              <input
                id="settings-name"
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <button
              type="submit"
              disabled={savingProfile}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {savingProfile ? "Saving..." : "Save profile"}
            </button>
          </form>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-semibold text-slate-900">
            Change password
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Use at least 8 characters with both letters and numbers.
          </p>

          <form onSubmit={handlePasswordSave} className="mt-5 space-y-4">
            {passwordStatus && (
              <InlineAlert
                variant={passwordStatus.variant}
                message={passwordStatus.message}
              />
            )}

            <div>
              <label
                htmlFor="current-password"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Current password
              </label>
              <input
                id="current-password"
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div>
              <label
                htmlFor="new-password"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                New password
              </label>
              <input
                id="new-password"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <button
              type="submit"
              disabled={savingPassword}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              {savingPassword ? "Updating..." : "Update password"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
