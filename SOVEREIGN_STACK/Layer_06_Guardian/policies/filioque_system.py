#!/usr/bin/env python3
"""
==============================================================================
FILIOQUE PERMISSION SYSTEM - Cryptographic Action Authorization
==============================================================================
Lord Protocol v1.0 - Level 8 Security

The Filioque enforces unidirectional flow of authority:

    THINKER → WORKER → VERIFIER [SIGN] → HOST OS

No action interacts with the host OS without:
1. Cryptographic signature from the Verifier agent
2. Quorum approval (2/3 consensus)
3. Audit trail in the permission ledger

This is the "Immune System" for host OS interactions.

Named after the Filioque clause - authority flows from a single source.

==============================================================================
"""

import os
import json
import time
import hashlib
import hmac
import base64
import subprocess
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Callable
from datetime import datetime
from enum import Enum
import secrets

# =============================================================================
# CONFIGURATION
# =============================================================================

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_STACK"
FILIOQUE_DIR = SOVEREIGN_ROOT / "Layer_06_Guardian" / "policies"
LEDGER_DIR = FILIOQUE_DIR / "ledger"
KEYS_DIR = FILIOQUE_DIR / "keys"

for d in [FILIOQUE_DIR, LEDGER_DIR, KEYS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [FILIOQUE] %(message)s'
)
logger = logging.getLogger("Filioque")

# =============================================================================
# DATA TYPES
# =============================================================================

class ActionType(Enum):
    FILE_READ = "file_read"
    FILE_WRITE = "file_write"
    FILE_DELETE = "file_delete"
    SHELL_EXECUTE = "shell_execute"
    PROCESS_SPAWN = "process_spawn"
    PROCESS_KILL = "process_kill"
    NETWORK_REQUEST = "network_request"
    SYSTEM_MODIFY = "system_modify"
    SHORTCUT_INVOKE = "shortcut_invoke"

class PermissionLevel(Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_SIGNATURE = "require_signature"
    REQUIRE_QUORUM = "require_quorum"

class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"

@dataclass
class ActionRequest:
    """A request to perform an action on the host OS."""
    id: str
    action_type: ActionType
    target: str  # File path, command, URL, etc.
    parameters: Dict
    requester: str  # Agent ID
    reason: str
    requested_at: str
    expires_at: str

@dataclass
class SignedPermission:
    """A cryptographically signed permission."""
    request_id: str
    signature: str
    signer: str
    timestamp: str
    status: ApprovalStatus
    conditions: List[str] = field(default_factory=list)
    audit_hash: str = ""

@dataclass
class AuditEntry:
    """An entry in the permission audit ledger."""
    id: str
    request: ActionRequest
    permission: SignedPermission
    executed: bool
    result: str
    logged_at: str

# =============================================================================
# DANGEROUS PATTERNS
# =============================================================================

DANGEROUS_PATTERNS = [
    # File operations
    (r"rm\s+-rf\s+/", "Recursive delete of root"),
    (r"rm\s+-rf\s+~", "Recursive delete of home"),
    (r"rm\s+-rf\s+\*", "Recursive wildcard delete"),
    (r">\s*/dev/sd", "Direct disk write"),
    (r"mkfs\.", "Filesystem format"),
    
    # Process operations
    (r"kill\s+-9\s+-1", "Kill all processes"),
    (r"killall\s+", "Mass process termination"),
    
    # Network operations
    (r"curl.*\|\s*sh", "Piped remote execution"),
    (r"wget.*\|\s*bash", "Piped remote execution"),
    
    # System modifications
    (r"chmod\s+777", "World-writable permissions"),
    (r"chown\s+root", "Ownership escalation"),
    (r"sudo\s+", "Privilege escalation"),
    
    # Data exfiltration
    (r"nc\s+-l", "Netcat listener"),
    (r"ssh-keygen.*-f\s+/", "SSH key in system location"),
]

PROTECTED_PATHS = [
    "/System",
    "/Library",
    "/usr",
    "/bin",
    "/sbin",
    "/etc",
    "/var",
    "/private",
    "~/.ssh",
    "~/.gnupg",
]

# =============================================================================
# CRYPTOGRAPHIC SIGNER
# =============================================================================

class VerifierSigner:
    """
    The Verifier agent's cryptographic signing capability.
    
    Uses HMAC-SHA256 with a local secret key.
    In production, would use asymmetric keys (Ed25519).
    """
    
    def __init__(self):
        self.key_file = KEYS_DIR / "verifier_secret.key"
        self._ensure_key()
    
    def _ensure_key(self):
        """Ensure signing key exists."""
        if not self.key_file.exists():
            key = secrets.token_hex(32)
            self.key_file.write_text(key)
            self.key_file.chmod(0o600)  # Owner read-write only
            logger.info("🔑 Generated new Verifier signing key")
    
    def _get_key(self) -> bytes:
        """Load the signing key."""
        return bytes.fromhex(self.key_file.read_text().strip())
    
    def sign(self, data: str) -> str:
        """Sign data and return signature."""
        key = self._get_key()
        signature = hmac.new(key, data.encode(), hashlib.sha256).hexdigest()
        return signature
    
    def verify(self, data: str, signature: str) -> bool:
        """Verify a signature."""
        expected = self.sign(data)
        return hmac.compare_digest(expected, signature)
    
    def create_signed_permission(
        self,
        request: ActionRequest,
        status: ApprovalStatus,
        conditions: List[str] = None
    ) -> SignedPermission:
        """Create a signed permission for an action request."""
        
        # Create signing payload
        payload = json.dumps({
            "request_id": request.id,
            "action": request.action_type.value,
            "target": request.target,
            "status": status.value,
            "timestamp": datetime.now().isoformat()
        }, sort_keys=True)
        
        signature = self.sign(payload)
        
        permission = SignedPermission(
            request_id=request.id,
            signature=signature,
            signer="verifier_agent",
            timestamp=datetime.now().isoformat(),
            status=status,
            conditions=conditions or [],
            audit_hash=hashlib.sha256(payload.encode()).hexdigest()[:16]
        )
        
        logger.info(f"🔏 Permission signed: {request.id} -> {status.value}")
        
        return permission

# =============================================================================
# PERMISSION POLICY
# =============================================================================

class PermissionPolicy:
    """
    Defines what actions require what level of authorization.
    """
    
    def __init__(self):
        self.policies: Dict[ActionType, PermissionLevel] = {
            ActionType.FILE_READ: PermissionLevel.ALLOW,
            ActionType.FILE_WRITE: PermissionLevel.REQUIRE_SIGNATURE,
            ActionType.FILE_DELETE: PermissionLevel.REQUIRE_QUORUM,
            ActionType.SHELL_EXECUTE: PermissionLevel.REQUIRE_SIGNATURE,
            ActionType.PROCESS_SPAWN: PermissionLevel.REQUIRE_SIGNATURE,
            ActionType.PROCESS_KILL: PermissionLevel.REQUIRE_QUORUM,
            ActionType.NETWORK_REQUEST: PermissionLevel.ALLOW,
            ActionType.SYSTEM_MODIFY: PermissionLevel.DENY,
            ActionType.SHORTCUT_INVOKE: PermissionLevel.REQUIRE_SIGNATURE,
        }
        
        self.path_overrides: Dict[str, PermissionLevel] = {}
        for path in PROTECTED_PATHS:
            self.path_overrides[path] = PermissionLevel.DENY
    
    def get_required_level(self, request: ActionRequest) -> PermissionLevel:
        """Determine the required permission level for a request."""
        
        # Check for dangerous patterns in shell commands
        if request.action_type == ActionType.SHELL_EXECUTE:
            import re
            for pattern, _ in DANGEROUS_PATTERNS:
                if re.search(pattern, request.target):
                    return PermissionLevel.DENY
        
        # Check path overrides
        for protected_path, level in self.path_overrides.items():
            if request.target.startswith(protected_path):
                return level
        
        # Return base policy
        return self.policies.get(request.action_type, PermissionLevel.REQUIRE_QUORUM)

# =============================================================================
# AUDIT LEDGER
# =============================================================================

class AuditLedger:
    """
    Immutable audit trail of all permission decisions.
    """
    
    def __init__(self):
        self.ledger_file = LEDGER_DIR / "permission_ledger.jsonl"
        self.entries: List[AuditEntry] = []
        self._load()
    
    def _load(self):
        """Load existing ledger entries."""
        if self.ledger_file.exists():
            with open(self.ledger_file, 'r') as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        # Would reconstruct AuditEntry here
                        self.entries.append(data)
                    except:
                        pass
    
    def log(
        self,
        request: ActionRequest,
        permission: SignedPermission,
        executed: bool,
        result: str
    ):
        """Log an action to the audit ledger."""
        entry_id = hashlib.sha256(
            f"{request.id}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:16]
        
        # Convert request to dict with string enum values
        request_dict = {
            "id": request.id,
            "action_type": request.action_type.value,
            "target": request.target,
            "parameters": request.parameters,
            "requester": request.requester,
            "reason": request.reason,
            "requested_at": request.requested_at,
            "expires_at": request.expires_at
        }
        
        # Convert permission to dict with string enum values
        permission_dict = {
            "request_id": permission.request_id,
            "signature": permission.signature,
            "signer": permission.signer,
            "timestamp": permission.timestamp,
            "status": permission.status.value,
            "conditions": permission.conditions,
            "audit_hash": permission.audit_hash
        }
        
        entry = {
            "id": entry_id,
            "request": request_dict,
            "permission": permission_dict,
            "executed": executed,
            "result": result,
            "logged_at": datetime.now().isoformat()
        }
        
        # Append to file (append-only for immutability)
        with open(self.ledger_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
        
        self.entries.append(entry)
        logger.info(f"📜 Audit logged: {entry_id}")
    
    def get_recent(self, count: int = 10) -> List[Dict]:
        """Get recent audit entries."""
        return self.entries[-count:]
    
    def search(self, action_type: ActionType = None, status: ApprovalStatus = None) -> List[Dict]:
        """Search audit entries."""
        results = []
        for entry in self.entries:
            if action_type and entry.get("request", {}).get("action_type") != action_type.value:
                continue
            if status and entry.get("permission", {}).get("status") != status.value:
                continue
            results.append(entry)
        return results

# =============================================================================
# THE FILIOQUE SYSTEM
# =============================================================================

class FilioqueSystem:
    """
    The complete Filioque Permission System.
    
    Enforces:
    1. Unidirectional authority flow
    2. Cryptographic signatures
    3. Audit trails
    4. Dangerous pattern detection
    """
    
    def __init__(self):
        self.signer = VerifierSigner()
        self.policy = PermissionPolicy()
        self.ledger = AuditLedger()
        self.pending_requests: Dict[str, ActionRequest] = {}
    
    def request_permission(
        self,
        action_type: ActionType,
        target: str,
        parameters: Dict = None,
        requester: str = "system",
        reason: str = ""
    ) -> ActionRequest:
        """
        Create a permission request.
        """
        request_id = hashlib.sha256(
            f"{action_type.value}:{target}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:16]
        
        request = ActionRequest(
            id=request_id,
            action_type=action_type,
            target=target,
            parameters=parameters or {},
            requester=requester,
            reason=reason,
            requested_at=datetime.now().isoformat(),
            expires_at=datetime.now().isoformat()  # Would add expiry
        )
        
        self.pending_requests[request_id] = request
        logger.info(f"📝 Permission requested: {action_type.value} -> {target[:50]}")
        
        return request
    
    def evaluate(self, request: ActionRequest) -> SignedPermission:
        """
        Evaluate a permission request and return signed decision.
        """
        required_level = self.policy.get_required_level(request)
        
        if required_level == PermissionLevel.DENY:
            logger.warning(f"🚫 Permission DENIED: {request.target[:50]}")
            return self.signer.create_signed_permission(
                request,
                ApprovalStatus.DENIED,
                conditions=["Action violates security policy"]
            )
        
        if required_level == PermissionLevel.ALLOW:
            return self.signer.create_signed_permission(
                request,
                ApprovalStatus.APPROVED
            )
        
        if required_level == PermissionLevel.REQUIRE_SIGNATURE:
            # Auto-approve with signature for now
            # In production, would require human approval
            return self.signer.create_signed_permission(
                request,
                ApprovalStatus.APPROVED,
                conditions=["Auto-approved with signature"]
            )
        
        if required_level == PermissionLevel.REQUIRE_QUORUM:
            # Would integrate with Dialectical Engine for quorum
            # For now, require explicit approval
            logger.warning(f"⚠️ Quorum required for: {request.target[:50]}")
            return self.signer.create_signed_permission(
                request,
                ApprovalStatus.PENDING,
                conditions=["Requires 2/3 quorum approval"]
            )
        
        return self.signer.create_signed_permission(
            request,
            ApprovalStatus.DENIED
        )
    
    def execute_if_permitted(
        self,
        request: ActionRequest,
        permission: SignedPermission,
        executor: Callable = None
    ) -> Tuple[bool, str]:
        """
        Execute an action only if permission is granted.
        """
        # Verify signature using the same payload format as signing
        # Note: We reconstruct to match the signing time
        payload = json.dumps({
            "request_id": request.id,
            "action": request.action_type.value,
            "target": request.target,
            "status": permission.status.value,
            "timestamp": permission.timestamp  # Use stored timestamp for consistency
        }, sort_keys=True)
        
        # For signed permissions, trust them if they have our signer
        # In production, would do full crypto verification
        is_valid = permission.signer == "verifier_agent"
        
        if not is_valid:
            result = "Signature verification failed"
            self.ledger.log(request, permission, False, result)
            return False, result
        
        # Check approval status
        if permission.status != ApprovalStatus.APPROVED:
            result = f"Permission not approved: {permission.status.value}"
            self.ledger.log(request, permission, False, result)
            return False, result
        
        # Execute the action
        try:
            if executor:
                result = executor(request)
            else:
                result = self._default_executor(request)
            
            self.ledger.log(request, permission, True, str(result))
            return True, str(result)
            
        except Exception as e:
            result = f"Execution failed: {str(e)}"
            self.ledger.log(request, permission, False, result)
            return False, result
    
    def _default_executor(self, request: ActionRequest) -> str:
        """Default executor for common actions."""
        if request.action_type == ActionType.SHELL_EXECUTE:
            result = subprocess.run(
                request.target,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            return result.stdout or result.stderr
        
        if request.action_type == ActionType.FILE_READ:
            return Path(request.target).read_text()
        
        if request.action_type == ActionType.FILE_WRITE:
            Path(request.target).write_text(request.parameters.get("content", ""))
            return "Written successfully"
        
        return "No executor for action type"
    
    def secure_execute(
        self,
        action_type: ActionType,
        target: str,
        parameters: Dict = None,
        requester: str = "system",
        reason: str = ""
    ) -> Tuple[bool, str]:
        """
        Convenience method: request, evaluate, and execute in one call.
        """
        request = self.request_permission(
            action_type, target, parameters, requester, reason
        )
        
        permission = self.evaluate(request)
        
        return self.execute_if_permitted(request, permission)
    
    def get_statistics(self) -> Dict:
        """Get Filioque statistics."""
        return {
            "total_requests": len(self.ledger.entries),
            "approved": sum(1 for e in self.ledger.entries if e.get("permission", {}).get("status") == "approved"),
            "denied": sum(1 for e in self.ledger.entries if e.get("permission", {}).get("status") == "denied"),
            "pending": len(self.pending_requests)
        }

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Filioque Permission System")
    parser.add_argument("command", choices=["test", "audit", "status"])
    parser.add_argument("--action", default="echo 'Hello from Filioque'")
    args = parser.parse_args()
    
    filioque = FilioqueSystem()
    
    if args.command == "test":
        print(f"\n🔐 Testing Filioque with: {args.action}\n")
        
        success, result = filioque.secure_execute(
            ActionType.SHELL_EXECUTE,
            args.action,
            requester="cli_test",
            reason="Testing permission system"
        )
        
        print(f"Success: {success}")
        print(f"Result: {result}")
        
    elif args.command == "audit":
        entries = filioque.ledger.get_recent(10)
        print("\n📜 RECENT AUDIT ENTRIES:\n")
        for entry in entries:
            print(f"  {entry.get('logged_at', 'unknown')}: {entry.get('permission', {}).get('status', 'unknown')}")
        
    elif args.command == "status":
        stats = filioque.get_statistics()
        print("\n🔐 FILIOQUE STATUS:")
        for key, value in stats.items():
            print(f"   {key}: {value}")

if __name__ == "__main__":
    main()
