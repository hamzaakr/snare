// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Hamza A.

//go:build !windows

package probe

import "syscall"

var refusedErrnos = []error{syscall.ECONNREFUSED}
