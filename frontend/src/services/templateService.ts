import { apiClient } from "./apiClient";
import type { TemplateInfo } from "../types";

export const templateService = {
  async getActive(): Promise<TemplateInfo> {
    const { data } = await apiClient.get<TemplateInfo>("/templates/active");
    return data;
  },
};
