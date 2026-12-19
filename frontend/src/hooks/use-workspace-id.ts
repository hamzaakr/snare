// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

"use client";

import { useParams } from "next/navigation";

export function useWorkspaceId(): string {
  const params = useParams<{ workspaceId: string }>();
  return params.workspaceId;
}
