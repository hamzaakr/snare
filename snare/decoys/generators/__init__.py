# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Decoy generators: one module per type plus the `GENERATORS` registry."""

from snare.db.enums import DecoyType
from snare.decoys.generators.api_token import ApiTokenGenerator
from snare.decoys.generators.aws_credentials import AwsCredentialsGenerator
from snare.decoys.generators.base import (
    DecoyDraft,
    GeneratedMaterial,
    Generator,
    GeneratorContext,
)
from snare.decoys.generators.db_credentials import DbCredentialsGenerator
from snare.decoys.generators.document import DocumentGenerator
from snare.decoys.generators.http_app import HttpAppGenerator
from snare.decoys.generators.kube_secret import KubeSecretGenerator
from snare.decoys.generators.mcp_server import McpServerGenerator
from snare.decoys.generators.rest_api import RestApiGenerator
from snare.decoys.generators.ssh_service import SshServiceGenerator
from snare.decoys.generators.url_canary import UrlCanaryGenerator

_ALL: list[Generator] = [
    UrlCanaryGenerator(),
    ApiTokenGenerator(),
    AwsCredentialsGenerator(),
    DbCredentialsGenerator(),
    KubeSecretGenerator(),
    DocumentGenerator(),
    HttpAppGenerator(),
    RestApiGenerator(),
    SshServiceGenerator(),
    McpServerGenerator(),
]
GENERATORS: dict[DecoyType, Generator] = {g.type: g for g in _ALL}

__all__ = ["GENERATORS", "DecoyDraft", "GeneratedMaterial", "Generator", "GeneratorContext"]
