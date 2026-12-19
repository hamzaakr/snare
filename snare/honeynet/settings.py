# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Snapshot of the honeynet settings (`SNARE__HONEYNET_*`) and its config hash.

The preflight result is bound to `config_hash()`: changing any setting that shapes a cell or
the checks invalidates the last preflight, and the controller stops starting cells until
`snare doctor --high-interaction` passes again.
"""

import dataclasses
import hashlib
import hmac
from dataclasses import dataclass

from snare import config, json_codec

SANDBOX_RUNTIMES = frozenset({"runsc", "kata", "kata-runtime", "kata-qemu", "kata-fc"})
"""Runtimes accepted as a sandbox: gVisor (`runsc`) first, Kata microVMs as the next step."""


@dataclass(frozen=True, slots=True)
class HoneynetSettings:
    enabled: bool = False
    docker_host: str = "unix:///var/run/docker.sock"
    docker_tls_ca: str = ""
    docker_tls_cert: str = ""
    docker_tls_key: str = ""
    runtime: str = "runsc"
    node_label: str = "snare.honeynet=dedicated"
    max_cells: int = 3
    cell_ttl_s: int = 3600
    idle_s: int = 900
    trigger_malicious: int = 80
    trigger_on_l3_use: bool = True
    trigger_window_s: int = 600
    preflight_max_age_s: int = 24 * 3600
    preflight_rerun_s: int = 6 * 3600
    egress_targets: tuple[str, ...] = ()
    production_cidrs: tuple[str, ...] = ()
    production_targets: tuple[str, ...] = ()
    probe_timeout_s: int = 3
    sensor_containers: tuple[str, ...] = ()
    egress_proxy_url: str = ""
    egress_proxy_container: str = ""
    image_web: str = "snare-honeynet/web:0.1.0"
    image_host: str = "snare-honeynet/host:0.1.0"
    image_db: str = "snare-honeynet/db:0.1.0"
    image_dc: str = "snare-honeynet/dc:0.1.0"
    image_imds: str = "snare-honeynet/imds:0.1.0"
    image_probe: str = "snare-honeynet/probe:0.1.0"
    memory_mb: int = 512
    cpus: float = 0.5
    pids_limit: int = 256
    domain: str = "blotx.internal"
    canary_dns_zone: str = ""
    trap_url: str = "http://trap.localhost:8080"

    @classmethod
    def from_env(cls) -> "HoneynetSettings":
        return cls(
            enabled=config.SNARE__HONEYNET_ENABLED,
            docker_host=config.SNARE__HONEYNET_DOCKER_HOST,
            docker_tls_ca=config.SNARE__HONEYNET_DOCKER_TLS_CA,
            docker_tls_cert=config.SNARE__HONEYNET_DOCKER_TLS_CERT,
            docker_tls_key=config.SNARE__HONEYNET_DOCKER_TLS_KEY,
            runtime=config.SNARE__HONEYNET_RUNTIME,
            node_label=config.SNARE__HONEYNET_NODE_LABEL,
            max_cells=config.SNARE__HONEYNET_MAX_CELLS,
            cell_ttl_s=config.SNARE__HONEYNET_CELL_TTL_SECONDS,
            idle_s=config.SNARE__HONEYNET_IDLE_SECONDS,
            trigger_malicious=config.SNARE__HONEYNET_TRIGGER_MALICIOUS,
            trigger_on_l3_use=config.SNARE__HONEYNET_TRIGGER_ON_L3_USE,
            trigger_window_s=config.SNARE__HONEYNET_TRIGGER_WINDOW_SECONDS,
            preflight_max_age_s=config.SNARE__HONEYNET_PREFLIGHT_MAX_AGE_SECONDS,
            preflight_rerun_s=config.SNARE__HONEYNET_PREFLIGHT_RERUN_SECONDS,
            egress_targets=tuple(config.SNARE__HONEYNET_EGRESS_TARGETS),
            production_cidrs=tuple(config.SNARE__HONEYNET_PRODUCTION_CIDRS),
            production_targets=tuple(config.SNARE__HONEYNET_PRODUCTION_TARGETS),
            probe_timeout_s=config.SNARE__HONEYNET_PROBE_TIMEOUT_SECONDS,
            sensor_containers=tuple(config.SNARE__HONEYNET_SENSOR_CONTAINERS),
            egress_proxy_url=config.SNARE__HONEYNET_EGRESS_PROXY_URL,
            egress_proxy_container=config.SNARE__HONEYNET_EGRESS_PROXY_CONTAINER,
            image_web=config.SNARE__HONEYNET_IMAGE_WEB,
            image_host=config.SNARE__HONEYNET_IMAGE_HOST,
            image_db=config.SNARE__HONEYNET_IMAGE_DB,
            image_dc=config.SNARE__HONEYNET_IMAGE_DC,
            image_imds=config.SNARE__HONEYNET_IMAGE_IMDS,
            image_probe=config.SNARE__HONEYNET_IMAGE_PROBE,
            memory_mb=config.SNARE__HONEYNET_MEMORY_MB,
            cpus=config.SNARE__HONEYNET_CPUS,
            pids_limit=config.SNARE__HONEYNET_PIDS_LIMIT,
            domain=config.SNARE__HONEYNET_DOMAIN,
            canary_dns_zone=config.SNARE__HONEYNET_CANARY_DNS_ZONE,
            trap_url=config.SNARE__PUBLIC_TRAP_URL,
        )

    def config_hash(self) -> str:
        """sha256 of every setting except the on/off switch (the preflight proves the
        environment, not whether the operator currently wants cells)."""
        values = dataclasses.asdict(self)
        values.pop("enabled")
        return hashlib.sha256(json_codec.dumps(values, sort_keys=True)).hexdigest()


def watermark_key() -> bytes:
    """Per-install key of the cell data generator, derived from `SNARE__LURE_SEED` so no new
    secret is needed; never planted in a cell."""
    return hmac.new(
        config.lure_seed().encode(), b"snare-honeynet-watermark", hashlib.sha256
    ).digest()
