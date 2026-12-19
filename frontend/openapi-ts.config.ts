// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

import { defineConfig } from "@hey-api/openapi-ts";

// Input is the OpenAPI JSON exported by `just gen-client`.
export default defineConfig({
  input: process.env.SNARE_OPENAPI ?? "/tmp/snare-openapi.json",
  output: "src/client",
  plugins: ["@hey-api/client-axios"],
});
