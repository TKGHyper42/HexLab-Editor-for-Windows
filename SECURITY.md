# Security policy

HexLab 0.1.0 RC1 is pre-release software. Use independent backups and read-only mode for sensitive originals. The hardware register workspace only exposes the fixed observed status request for the supported receiver; arbitrary report writes and firmware operations are intentionally excluded.

Report suspected corruption, unintended device access, crashes caused by malformed input, and security issues privately to the repository owner through GitHub's private vulnerability reporting feature if enabled. Otherwise request a private contact channel without disclosing sensitive details in a public issue.

Include the version, operating system, reproduction steps, and a synthetic sample when possible. Do not upload personal dumps, device instance paths, secrets, or confidential binaries.

The file editor uses best-effort metadata checks and staged replacement. It is not a sandbox or a guarantee against adversarial concurrent changes. No administrator privileges are required. Raw disks, device namespaces and direct process memory are outside the supported scope.
