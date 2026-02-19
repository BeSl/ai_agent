import { UploadedFile } from "../types";
import { request, BASE_URL } from "./client";

export const filesApi = {
  upload: async (file: File, chatId?: string): Promise<UploadedFile> => {
    const formData = new FormData();
    formData.append("file", file);
    const url = `/api/files/upload${chatId ? `?chat_id=${chatId}` : ""}`;
    const res = await fetch(url, { method: "POST", body: formData });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },

  downloadUrl: (fileId: string) => `/api/files/${fileId}/download`,
};
