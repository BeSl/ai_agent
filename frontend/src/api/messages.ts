import { Message } from "../types";
import { request } from "./client";

export const messagesApi = {
  list: (chatId: string) =>
    request<Message[]>(`/chats/${chatId}/messages`),
};
