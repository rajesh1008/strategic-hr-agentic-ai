# Governed catalogue publication (Flagship 2, T12)
Synthetic Hartwell-only, local SQLite, no real HRIS or employment decision. Run from the companion folder or this directory:

```
python -m pytest -q ch12_catalogue_publish
python ch12_catalogue_publish/run_catalogue_publish.py
```

Uses Python 3, SQLite and cryptography 46.0.4 (tested). The frozen-model regression also requires the R42 scikit-learn dependencies. Role strings are simulated identity assertions, not authentication. The local verifier trusts an out-of-band public key; private key only in test/demo. A production implementation requires independently authenticated service identities, trusted clock, secure key lifecycle and target-side authorisation/fencing; the target here trusts the simulated dispatcher. No model-derived proposal can enter the pilot queue. Manual steward evidence is synthetic and is not a validated instrument. The outbox and target use separate durable files; no distributed atomic commit is asserted. Superseded head and receipt mismatch require investigation, never a replay write. Failure injection demonstrates exceptions, not process-kill/power-loss or distributed fault-tolerance certification.
