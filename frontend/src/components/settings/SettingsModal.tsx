import { useState, useEffect } from "react";
import { X, Save, Loader2 } from "lucide-react";
import { useSettings } from "../../hooks/useSettings";
import { AppSettings } from "../../types";

interface Props {
  onClose: () => void;
}

export function SettingsModal({ onClose }: Props) {
  const { settings, loading, error, save } = useSettings();
  const [form, setForm] = useState<Partial<AppSettings>>({});
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (settings) setForm(settings);
  }, [settings]);

  const handleChange = (key: keyof AppSettings, value: string | number) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = async () => {
    await save(form);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-lg mx-4 shadow-2xl">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-700">
          <h2 className="text-lg font-semibold text-gray-100">Settings</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-200 transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <div className="px-6 py-4 space-y-5 max-h-[70vh] overflow-y-auto">
          {/* LLM Section */}
          <section>
            <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
              LLM Provider
            </h3>
            <div className="space-y-3">
              <Field
                label="API Base URL"
                value={form.llm_base_url || ""}
                onChange={(v) => handleChange("llm_base_url", v)}
                placeholder="http://host.docker.internal:11434/v1"
              />
              <Field
                label="API Key"
                value={form.llm_api_key || ""}
                onChange={(v) => handleChange("llm_api_key", v)}
                type="password"
                placeholder="ollama (or sk-...)"
              />
              <Field
                label="Model"
                value={form.llm_model || ""}
                onChange={(v) => handleChange("llm_model", v)}
                placeholder="qwen2.5-coder:32b"
              />
              <div className="grid grid-cols-2 gap-3">
                <Field
                  label="Temperature"
                  value={String(form.llm_temperature ?? "")}
                  onChange={(v) => handleChange("llm_temperature", parseFloat(v) || 0)}
                  type="number"
                  placeholder="0.1"
                />
                <Field
                  label="Max Tokens"
                  value={String(form.llm_max_tokens ?? "")}
                  onChange={(v) => handleChange("llm_max_tokens", parseInt(v) || 4096)}
                  type="number"
                  placeholder="4096"
                />
              </div>
            </div>
          </section>

          {/* ClickHouse Section */}
          <section>
            <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
              ClickHouse
            </h3>
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <Field
                  label="Host"
                  value={form.clickhouse_host || ""}
                  onChange={(v) => handleChange("clickhouse_host", v)}
                  placeholder="clickhouse"
                />
                <Field
                  label="Port"
                  value={String(form.clickhouse_port ?? "")}
                  onChange={(v) => handleChange("clickhouse_port", parseInt(v) || 8123)}
                  type="number"
                  placeholder="8123"
                />
              </div>
              <Field
                label="Database"
                value={form.clickhouse_db || ""}
                onChange={(v) => handleChange("clickhouse_db", v)}
                placeholder="analytics"
              />
              <div className="grid grid-cols-2 gap-3">
                <Field
                  label="User"
                  value={form.clickhouse_user || ""}
                  onChange={(v) => handleChange("clickhouse_user", v)}
                  placeholder="analytics"
                />
                <Field
                  label="Password"
                  value={form.clickhouse_password || ""}
                  onChange={(v) => handleChange("clickhouse_password", v)}
                  type="password"
                  placeholder="analytics"
                />
              </div>
            </div>
          </section>

          {error && (
            <p className="text-red-400 text-sm">{error}</p>
          )}
        </div>

        <div className="flex justify-end gap-3 px-6 py-4 border-t border-gray-700">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-gray-400 hover:text-gray-200 hover:bg-gray-800 transition-colors text-sm"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm transition-colors disabled:opacity-60"
          >
            {loading ? (
              <Loader2 size={14} className="animate-spin" />
            ) : saved ? (
              "Saved!"
            ) : (
              <>
                <Save size={14} />
                Save
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  type = "text",
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  type?: string;
  placeholder?: string;
}) {
  return (
    <div>
      <label className="block text-xs text-gray-400 mb-1">{label}</label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full bg-gray-800 border border-gray-600 rounded-lg px-3 py-2 text-gray-100 placeholder-gray-600 text-sm focus:outline-none focus:border-blue-500"
      />
    </div>
  );
}
