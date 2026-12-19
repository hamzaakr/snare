// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

import { redirect } from "next/navigation";

export default async function WorkspaceIndex({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const { workspaceId } = await params;
  redirect(`/workspaces/${workspaceId}/overview`);
}
