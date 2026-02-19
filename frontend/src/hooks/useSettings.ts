import { useState, useEffect } from "react";
import { settingsApi } from "../api/settings";
import { AppSettings } from "../types";

export function useSettings() {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    settingsApi.get().then(setSettings).catch((e) => setError(String(e)));
  }, []);

  const save = async (data: Partial<AppSettings>) => {
    setLoading(true);
    setError(null);
    try {
      const updated = await settingsApi.update(data);
      setSettings(updated);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  };

  return { settings, loading, error, save };
}
