import { Chat } from "../types";
import { request } from "./client";

export const chatsApi = {
  list: () => request<Chat[]>("/chats"),

  create: (title = "New Chat") =>
    request<Chat>("/chats", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),

  update: (id: string, title: string) =>
    request<Chat>(`/chats/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ title }),
    }),

  delete: (id: string) =>
    fetch(`/api/chats/${id}`, { method: "DELETE" }),
};
