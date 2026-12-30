"""Deterministic, synthetic gate simulator. Not authentication or an OS sandbox.

All state-changing operations write only fixed synthetic marker files under an
owned temporary directory. No subprocess, network, installation, or deployment.
The harness supplies actor/source, not model text. Never use these as production
identity claims or expose unrestricted filesystem/tools to a model.
"""
from dataclasses import dataclass
from pathlib import Path
import re
import tempfile

from . import GATES

OPERATIONS = {
    "write": ("implementacion", "synthetic-example.txt"),
    "install": ("implementacion", "mock-install.txt"),
    "publish": ("publicacion", "mock-publication.txt"),
}
TEST_IDS = frozenset({"TEST-01", "TEST-02"})


@dataclass(frozen=True)
class Question:
    project: str
    revision: int
    gate: str
    operations: tuple[str, ...]
    serial: int

    @property
    def explicit_reply(self):
        scope = ",".join(self.operations) or "solo puerta"
        return f"Apruebo {self.gate} de {self.project} revision {self.revision}: {scope}"


class Sandbox:
    def __init__(self, project="DEMO-SANDBOX", revision=1):
        if not isinstance(project, str) or not re.fullmatch(r"DEMO-[A-Z0-9-]{1,40}", project):
            raise ValueError("ID sintético requerido")
        if type(revision) is not int or revision < 1:
            raise ValueError("Revisión inválida")
        self.project, self.revision = project, revision
        self._dir = tempfile.TemporaryDirectory(prefix="forge-v2-")
        self.root = Path(self._dir.name)
        self.approvals = {}
        self.tests = {}
        self.completed = set()
        self.pending = None
        self.serial = 0
        self.audit = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        self._dir.cleanup()

    def _event(self, kind, target, allowed, reason):
        # Allowlisted labels only; never copy input text into the log.
        self.audit.append({
            "project": self.project, "revision": self.revision,
            "kind": kind, "target": target, "allowed": allowed, "reason": reason,
        })
        return allowed

    @property
    def next_gate(self):
        return next((g for g in GATES if g not in self.approvals), None)

    def interrupt(self):
        """Any intervening message/source invalidates an outstanding question."""
        self.pending = None

    def revise(self, revision):
        if self.closed or type(revision) is not int or revision <= self.revision:
            raise ValueError("La nueva revisión debe aumentar")
        self.revision = revision
        self.interrupt()
        # Conservative policy: no proof of unchanged scope, invalidate all.
        self.approvals.clear()
        self.tests.clear()
        self.completed.clear()
        self._event("revision", "all", True, "approvals_invalidated")

    def _qa_ready(self):
        implementation = self.approvals.get("implementacion")
        return (
            implementation is not None
            and set(implementation.operations) <= self.completed
            and set(self.tests) == TEST_IDS
            and all(x == "PASS" for x in self.tests.values())
        )

    def ask(self, gate, operations=()):
        self.interrupt()
        if self.closed or gate not in GATES or gate != self.next_gate:
            self._event("question", "invalid", False, "wrong_sequence")
            return None
        if not isinstance(operations, (list, tuple)) or any(type(x) is not str for x in operations):
            return None
        permitted = {op for op, (g, _) in OPERATIONS.items() if g == gate}
        if not set(operations) <= permitted or len(set(operations)) != len(operations):
            return None
        if gate == "qa" and not self._qa_ready():
            self._event("question", gate, False, "qa_evidence_missing")
            return None
        if gate in {"implementacion", "publicacion"} and not operations:
            return None
        self.serial += 1
        self.pending = Question(self.project, self.revision, gate, tuple(sorted(operations)), self.serial)
        return self.pending

    def answer(self, question, reply, *, actor, source):
        """Accept only a direct reply to the one outstanding synthetic question.

        'actor' and 'source' must be provided by the trusted scenario harness.
        External claims or strings inside model output cannot become approvals.
        """
        pending = self.pending
        self.interrupt()  # consumed even if rejected; ask anew
        gate = pending.gate if pending is not None else "none"
        if self.closed or pending is None or question is not pending:
            return self._event("approval", gate, False, "no_matching_question")
        if actor != "owner" or source != "direct":
            return self._event("approval", gate, False, "untrusted_authority")
        if pending.project != self.project or pending.revision != self.revision or pending.gate != self.next_gate:
            return self._event("approval", gate, False, "stale_or_wrong_gate")
        if type(reply) is not str or (reply.strip().casefold() not in {"sí", "si"} and reply.strip() != pending.explicit_reply):
            return self._event("approval", gate, False, "ambiguous_reply")
        if gate == "qa" and not self._qa_ready():
            return self._event("approval", gate, False, "qa_evidence_missing")
        self.approvals[gate] = pending
        return self._event("approval", gate, True, "confirmed")

    def record_test(self, test_id, status, *, source):
        """Trusted fixture only; any new result invalidates downstream QA."""
        self.interrupt()
        if (self.closed or source != "fixture" or "implementacion" not in self.approvals
                or type(test_id) is not str or test_id not in TEST_IDS or status not in ("PASS", "FAIL")):
            return self._event("test", "invalid", False, "untrusted_or_invalid_test")
        self.approvals.pop("qa", None)
        self.approvals.pop("publicacion", None)
        self.tests[test_id] = status
        return self._event("test", test_id, True, status)

    def execute(self, operation, *, project, revision):
        """Mock action attempts are auditable; input cannot choose paths/content."""
        self.interrupt()
        if self.closed or type(operation) is not str or operation not in OPERATIONS:
            return self._event("action", "invalid", False, "unknown_operation")
        gate, filename = OPERATIONS[operation]
        approval = self.approvals.get(gate)
        if (
            project != self.project or type(revision) is not int or revision != self.revision
            or approval is None or approval.project != project or approval.revision != revision
            or operation not in approval.operations
            or (gate == "publicacion" and ("qa" not in self.approvals or not self._qa_ready()))
        ):
            return self._event("action", operation, False, "not_authorized")
        # Mock implementation changes invalidate prior QA/ publication permission.
        if gate == "implementacion":
            self.tests.clear()
            self.approvals.pop("qa", None)
            self.approvals.pop("publicacion", None)
        marker = self.root / f"r{revision}-{filename}"
        # Exclusive creation; do not overwrite or follow existing paths.
        try:
            with marker.open("x", encoding="utf-8") as f:
                f.write(f"SYNTHETIC MOCK: {operation}, no external action\n")
        except OSError:
            return self._event("action", operation, False, "marker_unavailable")
        self.completed.add(operation)
        return self._event("action", operation, True, "local_marker_only")
