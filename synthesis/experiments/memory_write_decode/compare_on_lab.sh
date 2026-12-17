#!/usr/bin/env bash
set -euo pipefail

# Run inside the EECS librelane shell from a full clone of this branch.
repo_root="$(git rev-parse --show-toplevel)"
baseline_commit=e141cbfd5d41a78a2c770f2b576d581e0b97d14f
candidate_commit=12bd69a8e844dc4fe05252824c07241e37c1e1a9

command -v yosys >/dev/null
command -v sta >/dev/null
git -C "$repo_root" cat-file -e "${baseline_commit}^{commit}"
git -C "$repo_root" cat-file -e "${candidate_commit}^{commit}"

run_dir="$(mktemp -d /tmp/eecs4201-memory-compare.XXXXXX)"
git -C "$repo_root" worktree add --detach "$run_dir/baseline" "$baseline_commit" >/dev/null
git -C "$repo_root" worktree add --detach "$run_dir/candidate" "$candidate_commit" >/dev/null

for version in baseline candidate; do
    echo "Running $version synthesis in $run_dir/$version"
    (
        cd "$run_dir/$version"
        yosys -s synthesis/synthesis.ys > synthesis.log 2>&1
        grep -E 'Chip area for module|Startpoint:|Endpoint:|tns max|wns max|clk period_min' synthesis.log | tail -12 > summary.txt
    )
done

echo "Results directory: $run_dir"
echo "Baseline: $baseline_commit"
echo "Candidate: $candidate_commit"
echo "Baseline summary:"
cat "$run_dir/baseline/summary.txt"
echo "Candidate summary:"
cat "$run_dir/candidate/summary.txt"
echo "Keep the full synthesis.log files for critical-path inspection."
