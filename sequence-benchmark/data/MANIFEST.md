# Manifest and hashes
- data/synth_slice.py + data/otto_aggregates.json regenerate data/pilot_slice.tsv
  byte-identically: sha256 62629d72f439a1c93dd2b36192605f1e64940a5be1027ad47fe67cd9f5279107
  (200 sessions, 10,760 events, ids "1000001".."1000200").
- oracle/oracle_trial.py is the independent frozen reference. It was written before the
  trial, run only after both sides' first submissions locked. The packaged copy differs
  from the executed original ONLY in its input/output file paths (documented);
  oracle/oracle_trial_gold.json is its output.
- submissions/ holds both first-pass submissions verbatim (hashes in
  results/normalized_results.json).
- results/ holds the normalized first-pass outputs, the execution request log, and the
  oracle-vs-first-pass comparison.
