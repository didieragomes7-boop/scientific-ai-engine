from infrastructure.system_fingerprint import SystemFingerprint


class CompatibilityGuard:

    def __init__(self, fingerprint=None):

        self.fingerprint = (
            fingerprint
            if fingerprint is not None
            else SystemFingerprint().generate()
        )

        computed = SystemFingerprint.digest(
            self.fingerprint["configuration"]
        )

        if computed != self.fingerprint["sha256"]:
            raise ValueError(
                "Invalid current system fingerprint"
            )

    def evaluate(self, knowledge):

        current_hash = self.fingerprint["sha256"]
        stored_hash = knowledge.get("system_sha256")

        report = {
            "profile_id": knowledge["profile_id"],
            "profile_type": knowledge["profile_type"],
            "profile_version": knowledge["profile_version"],
            "current_system_sha256": current_hash,
            "stored_system_sha256": stored_hash,
            "compatible": False
        }

        if stored_hash is None:

            report["status"] = "unverified"
            report["reason"] = (
                "Missing system fingerprint"
            )

        elif stored_hash != current_hash:

            report["status"] = "incompatible"
            report["reason"] = (
                "System fingerprint mismatch"
            )

        else:

            report["status"] = "compatible"
            report["compatible"] = True
            report["reason"] = (
                "Exact system fingerprint match"
            )

        return report
