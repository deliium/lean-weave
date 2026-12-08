"""Stable local Python integration surface for lean-weave.

Importing this package has no side effects: no provider construction, no
filesystem layout, no Git status scan, and no transport SDK import.
"""

from lean_weave.integration.contracts import (
    API_VERSION,
    Capabilities,
    DiffRequest,
    FeatureDiff,
    FeatureRequest,
    FeatureResult,
    FeatureStatus,
    ResultRequest,
    ReviewChallenge,
    ReviewDecisionRequest,
    ReviewRequest,
    ServiceError,
    StartRequest,
    StartResult,
)
from lean_weave.integration.service import FeatureService, WorkspaceScope

__all__ = [
    "API_VERSION",
    "Capabilities",
    "DiffRequest",
    "FeatureDiff",
    "FeatureRequest",
    "FeatureResult",
    "FeatureService",
    "FeatureStatus",
    "ResultRequest",
    "ReviewChallenge",
    "ReviewDecisionRequest",
    "ReviewRequest",
    "ServiceError",
    "StartRequest",
    "StartResult",
    "WorkspaceScope",
]
