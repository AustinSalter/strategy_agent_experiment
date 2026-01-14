#!/usr/bin/env python3
"""
Strategy Agent Output Evaluator

Scores outputs on insight coverage, actionability, evidence density, and compression efficiency.

NOTE: Customize the check_insight_coverage() function for your specific dataset.
The patterns below are examples - replace with domain-relevant insight checks.
"""

import json
import re
from pathlib import Path
from typing import Dict, Any


def count_numbers(text: str) -> int:
    """Count specific numbers in text (with units like %, $, M, K)."""
    patterns = [
        r'\$[\d,.]+[MKB]?',           # Currency: $6.9M, $664K
        r'[\d,.]+%',                   # Percentages: 70.3%, 0.59%
        r'[\d,.]+x',                   # Multipliers: 10.4x
        r'\b\d+\.?\d*[MKB]\b',        # Amounts: 6.9M, 7.4M
        r'\b\d{1,3}(?:,\d{3})+\b',    # Large numbers: 35,700,000
        r'\b\d+\.\d+\b',              # Decimals: 0.0059, 1.85
    ]

    total = 0
    for pattern in patterns:
        total += len(re.findall(pattern, text, re.I))
    return total


def check_insight_coverage(output: str) -> Dict[str, bool]:
    """Check which key insights are present in output.

    CUSTOMIZE THIS: Replace patterns with domain-specific insight checks.
    These should be things the agent must DERIVE from raw data.
    """
    output_lower = output.lower()

    return {
        # Example: Primary metric identified
        "primary_metric_identified": any([
            bool(re.search(r'\d+\.?\d*x|advantage|dominan', output_lower)),
            bool(re.search(r'revenue.*\$|conversion.*rate', output_lower)),
        ]),

        # Example: Comparison between groups
        "comparison_performed": any([
            bool(re.search(r'vs\.?|versus|compared|than', output_lower)),
            bool(re.search(r'outperform|underperform', output_lower)),
        ]),

        # Example: Trend or pattern identified
        "trend_identified": any([
            bool(re.search(r'trend|pattern|growth|decline', output_lower)),
            bool(re.search(r'increase|decrease|change', output_lower)),
        ]),

        # Example: Dependency or relationship found
        "dependency_identified": any([
            bool(re.search(r'depend|require|correlat|relat', output_lower)),
            bool(re.search(r'catalyst|driver|cause', output_lower)),
        ]),

        # Example: Data quality issue flagged
        "data_quality_flagged": any([
            bool(re.search(r'data quality|anomal|inconsisten', output_lower)),
            bool(re.search(r'duplicate|missing|error', output_lower)),
            bool(re.search(r'drop|change.*methodology', output_lower)),
        ]),

        # Example: Methodology concern addressed
        "methodology_addressed": any([
            bool(re.search(r'methodology|approach|calculation', output_lower)),
            bool(re.search(r'naming|collision|misclass', output_lower)),
            bool(re.search(r'taxonomy|attribution', output_lower)),
        ])
    }


def check_actionability(output: str) -> Dict[str, bool]:
    """Check if output contains actionable recommendations."""
    output_lower = output.lower()

    return {
        "clear_action_stated": any([
            "hold" in output_lower and "present" in output_lower,
            "recommend" in output_lower,
            bool(re.search(r'action.*:|primary.*action', output_lower)),
            "do not" in output_lower and "until" in output_lower
        ]),

        "blockers_identified": any([
            "blocker" in output_lower,
            "contingent" in output_lower,
            "until" in output_lower and "valid" in output_lower,
            "before" in output_lower and "present" in output_lower
        ]),

        "timeline_provided": any([
            "week" in output_lower,
            bool(re.search(r'\d+\s*days?', output_lower)),
            "timeline" in output_lower
        ]),

        "success_criteria_defined": any([
            "success" in output_lower and "criteria" in output_lower,
            "endorse" in output_lower or "approve" in output_lower,
            "goal" in output_lower,
            "outcome" in output_lower and "expect" in output_lower
        ])
    }


def check_counterarguments(output: str) -> Dict[str, bool]:
    """Check if output addresses potential counter-arguments."""
    output_lower = output.lower()

    return {
        # Alternative interpretation addressed
        "alternative_addressed": any([
            bool(re.search(r'alternative|other.*interpret', output_lower)),
            bool(re.search(r'competitor.*claim|could.*argue', output_lower)),
        ]),

        # Limitations acknowledged
        "limitations_acknowledged": any([
            "limitation" in output_lower,
            "caveat" in output_lower,
            "however" in output_lower,
            "although" in output_lower,
        ]),

        # Validity of alternative views assessed
        "validity_assessed": any([
            "valid" in output_lower,
            "mislead" in output_lower,
            "partial" in output_lower,
            "confound" in output_lower,
        ]),

        # Response prepared
        "response_prepared": any([
            "counter" in output_lower,
            "response" in output_lower,
            "rebuttal" in output_lower,
            "but" in output_lower and "because" in output_lower,
        ])
    }


def evaluate_output(output_path: Path) -> Dict[str, Any]:
    """Evaluate a single output file and return scores."""

    with open(output_path) as f:
        data = json.load(f)

    # Get output text - handle both single-pass and two-pass formats
    if "pass_2_output" in data:
        output_text = data["pass_2_output"]
        token_count = data.get("pass_2_tokens", len(output_text.split()))
        is_two_pass = True
    else:
        output_text = data.get("output", "")
        token_count = data.get("output_tokens", len(output_text.split()))
        is_two_pass = False

    # Run all checks
    insight_checks = check_insight_coverage(output_text)
    action_checks = check_actionability(output_text)
    counter_checks = check_counterarguments(output_text)
    num_count = count_numbers(output_text)

    # Calculate scores
    insight_score = sum(insight_checks.values()) / len(insight_checks)
    action_score = sum(action_checks.values()) / len(action_checks)
    counter_score = sum(counter_checks.values()) / len(counter_checks)

    # Evidence density: numbers per 1000 tokens
    evidence_density = (num_count / token_count * 1000) if token_count > 0 else 0

    # Compression efficiency: insight score per 100 tokens
    compression_efficiency = (insight_score / (token_count / 100)) if token_count > 0 else 0

    # Composite score (weighted)
    composite = (
        insight_score * 0.30 +                              # 30%: insight coverage
        action_score * 0.25 +                               # 25%: actionability
        min(evidence_density / 15, 1.0) * 0.20 +           # 20%: evidence density (capped)
        counter_score * 0.15 +                              # 15%: counterargument rigor
        min(compression_efficiency * 8, 1.0) * 0.10        # 10%: compression efficiency (capped)
    )

    return {
        "file": str(output_path.name),
        "output_tokens": token_count,
        "is_two_pass": is_two_pass,
        "numbers_found": num_count,

        "insight_checks": insight_checks,
        "insight_score": round(insight_score, 3),

        "action_checks": action_checks,
        "action_score": round(action_score, 3),

        "counter_checks": counter_checks,
        "counter_score": round(counter_score, 3),

        "evidence_density": round(evidence_density, 2),
        "compression_efficiency": round(compression_efficiency, 4),

        "composite_score": round(composite, 3)
    }


def interpret_score(score: float) -> str:
    """Interpret composite score."""
    if score >= 0.85:
        return "EXCELLENT - Ready for stakeholder use"
    elif score >= 0.70:
        return "GOOD - Minor gaps, usable"
    elif score >= 0.50:
        return "ADEQUATE - Significant gaps"
    else:
        return "POOR - Missing critical elements"


def main():
    base_path = Path(__file__).parent.parent  # Go up from eval/

    print("=" * 70)
    print("STRATEGY AGENT OUTPUT EVALUATION")
    print("=" * 70)
    print()

    all_results = {}

    # Experiment A: Verbosity comparison
    print("=== Experiment A: Verbosity Comparison ===\n")

    exp_a_path = base_path / "outputs/exp_a_verbosity"
    exp_a_files = list(exp_a_path.glob("*_output.json")) if exp_a_path.exists() else []

    if not exp_a_files:
        print("No outputs found. Run experiment first: python run_experiment.py\n")
    else:
        for output_file in sorted(exp_a_files):
            name = output_file.stem.replace("_output", "")
            try:
                result = evaluate_output(output_file)
                all_results[name] = result

                print(f"[{name}]")
                print(f"   Tokens: {result['output_tokens']}")
                print(f"   Insight coverage: {result['insight_score']:.0%} ({sum(result['insight_checks'].values())}/{len(result['insight_checks'])})")
                print(f"   Actionability: {result['action_score']:.0%}")
                print(f"   Evidence density: {result['evidence_density']:.1f} nums/1000 tokens")
                print(f"   Counterarguments: {result['counter_score']:.0%}")
                print(f"   -> Composite: {result['composite_score']:.2f} ({interpret_score(result['composite_score'])})")
                print()

            except Exception as e:
                print(f"[ERROR] {name}: {e}\n")

    # Experiment B: Two-pass
    print("=== Experiment B: Two-Pass Architecture ===\n")

    two_pass_path = base_path / "outputs/exp_b_twopass/two_pass_output.json"

    if two_pass_path.exists():
        try:
            result = evaluate_output(two_pass_path)
            all_results["two_pass"] = result

            # Also get pass 1 stats
            with open(two_pass_path) as f:
                raw_data = json.load(f)

            print(f"[two_pass] (compressed output)")
            print(f"   Pass 1 tokens: {raw_data.get('pass_1_tokens', 'N/A')}")
            print(f"   Pass 2 tokens: {result['output_tokens']}")
            compression_ratio = raw_data.get('pass_1_tokens', 1) / result['output_tokens']
            print(f"   Compression: {compression_ratio:.1f}x")
            print(f"   Insight coverage: {result['insight_score']:.0%} ({sum(result['insight_checks'].values())}/{len(result['insight_checks'])})")
            print(f"   Actionability: {result['action_score']:.0%}")
            print(f"   Evidence density: {result['evidence_density']:.1f} nums/1000 tokens")
            print(f"   Counterarguments: {result['counter_score']:.0%}")
            print(f"   -> Composite: {result['composite_score']:.2f} ({interpret_score(result['composite_score'])})")
            print()

        except Exception as e:
            print(f"[ERROR] two_pass: {e}\n")
    else:
        print("No two-pass output found.\n")

    # Comparison table
    if all_results:
        print("=" * 70)
        print("COMPARISON SUMMARY")
        print("=" * 70)
        print()
        print(f"{'Agent':<15} {'Tokens':>8} {'Insight':>8} {'Action':>8} {'Composite':>10} {'Efficiency':>12}")
        print("-" * 70)

        for name in ["v1_dense", "v2_moderate", "v3_verbose", "two_pass"]:
            if name in all_results:
                r = all_results[name]
                eff = r['insight_score'] / (r['output_tokens'] / 100)
                print(f"{name:<15} {r['output_tokens']:>8} {r['insight_score']:>7.0%} {r['action_score']:>7.0%} {r['composite_score']:>10.2f} {eff:>11.3f}")

        print()

        # Winner determination
        if len(all_results) > 1:
            print("ANALYSIS:")
            print("-" * 70)

            # Best composite
            best_composite = max(all_results.items(), key=lambda x: x[1]['composite_score'])
            print(f"[+] Best composite score: {best_composite[0]} ({best_composite[1]['composite_score']:.2f})")

            # Most efficient
            efficiencies = {k: v['insight_score'] / (v['output_tokens'] / 100) for k, v in all_results.items()}
            best_efficient = max(efficiencies.items(), key=lambda x: x[1])
            print(f"[+] Most efficient: {best_efficient[0]} ({best_efficient[1]:.3f} insight/100 tokens)")

            # Two-pass vs single-pass comparison
            if "two_pass" in all_results and "v2_moderate" in all_results:
                tp = all_results["two_pass"]
                v2 = all_results["v2_moderate"]

                print()
                print("TWO-PASS vs V2_MODERATE:")
                composite_diff = tp['composite_score'] - v2['composite_score']
                token_diff = tp['output_tokens'] - v2['output_tokens']

                if composite_diff > 0.1 and token_diff <= 0:
                    print(f"  -> TWO-PASS WINS: +{composite_diff:.2f} composite, {token_diff:+d} tokens")
                    print("  -> Recommendation: Adopt two-pass for complex analyses")
                elif composite_diff < -0.1:
                    print(f"  -> V2_MODERATE WINS: Two-pass lost {-composite_diff:.2f} composite")
                    print("  -> Recommendation: Single-pass sufficient, skip two-pass complexity")
                else:
                    print(f"  -> COMPARABLE: {composite_diff:+.2f} composite difference")
                    print("  -> Recommendation: Use two-pass only when expansion insights are valuable")

    # Save detailed results
    results_path = base_path / "eval/results.json"
    with open(results_path, 'w') as f:
        json.dump(all_results, f, indent=2)

    print()
    print(f"Detailed results saved to: {results_path}")


if __name__ == "__main__":
    main()
