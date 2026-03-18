"use client";

import useSWR from "swr";
import api from "@/lib/api";
import type {
  AdminActivityListResponse,
  AdminCalendarResponse,
  AdminUserItem,
  AdminUserListResponse,
} from "@/types/admin";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

export function useAdminUsers() {
  const { data, error, mutate, isLoading } = useSWR<AdminUserListResponse>(
    "/admin/users",
    fetcher
  );

  const createUser = async (payload: {
    email: string;
    full_name: string;
    password: string;
    role: "professor" | "coordenador";
    designated_subject?: string | null;
  }): Promise<AdminUserItem> => {
    const res = await api.post<AdminUserItem>("/admin/users", payload);
    await mutate();
    return res.data;
  };

  const setUserStatus = async (userId: string, isActive: boolean): Promise<AdminUserItem> => {
    const res = await api.patch<AdminUserItem>(`/admin/users/${userId}/status`, {
      is_active: isActive,
    });
    await mutate();
    return res.data;
  };

  const updateUser = async (
    userId: string,
    payload: {
      email: string;
      full_name: string;
      role: "professor" | "coordenador";
      designated_subject?: string | null;
      password?: string;
    }
  ): Promise<AdminUserItem> => {
    const res = await api.patch<AdminUserItem>(`/admin/users/${userId}`, payload);
    await mutate();
    return res.data;
  };

  return {
    users: data?.items ?? [],
    total: data?.total ?? 0,
    isLoading,
    error,
    createUser,
    setUserStatus,
    updateUser,
    refresh: mutate,
  };
}

export function useAdminActivity() {
  const { data, error, isLoading, mutate } = useSWR<AdminActivityListResponse>(
    "/admin/activity",
    fetcher,
    { refreshInterval: 15000 }
  );

  return {
    activity: data?.items ?? [],
    total: data?.total ?? 0,
    isLoading,
    error,
    refresh: mutate,
  };
}

export function useAdminCalendar() {
  const { data, error, isLoading, mutate } = useSWR<AdminCalendarResponse>(
    "/admin/calendar",
    fetcher,
    { refreshInterval: 30000 }
  );

  return {
    events: data?.items ?? [],
    total: data?.total ?? 0,
    isLoading,
    error,
    refresh: mutate,
  };
}
