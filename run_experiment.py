#!/usr/bin/env python3
"""
Strategy Agent Verbosity Experiment Runner

Compares output quality across verbosity levels and tests two-pass architecture.
"""

import json
import time
import os
from pathlib import Path
from datetime import datetime

try:
    from anthropic import Anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False
    print("Warning: anthropic package not installed. Run: pip install anthropic")


def load_agent_spec(spec_path: str) -> str:
    """Load agent spec as string for system prompt."""
    with open(spec_path) as f:
        return f.read()


def load_input_context(context_path: str) -> dict:
    """Load standardized input context."""
    with open(context_path) as f:
        return json.load(f)


def run_agent(client, agent_spec: str, input_context: dict, max_tokens: int, model: str = "claude-sonnet-4-20250514") -> dict:
    """Run single agent and capture output + metrics."""
    
    system_prompt = f"""You are a retail media analyst. Follow this agent specification exactly:

{agent_spec}

Respond according to the output_schema defined in the spec. Do not deviate from the format.
If the spec requires JSON output, respond with valid JSON only - no markdown code blocks."""

    user_message = f"""Analyze this attribution data and provide your assessment:

{json.dumps(input_context, indent=2)}"""

    start_time = time.time()
    
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}]
    )
    
    elapsed = time.time() - start_time
    
    return {
        "output": response.content[0].text,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "elapsed_seconds": elapsed,
        "model": model,
        "timestamp": datetime.now().isoformat()
    }


def run_two_pass(client, spec: str, input_context: dict, model: str = "claude-sonnet-4-20250514") -> dict:
    """Run two-pass architecture: expand then compress."""
    
    # Pass 1: Expansion
    expand_system = """You are in EXPANSION mode. Your job is to think thoroughly about this attribution data.

Mark important elements with these tags:
- [INSIGHT] — A non-obvious observation worth preserving
- [EVIDENCE] — A specific data point that supports a claim  
- [RISK] — Something that could undermine the analysis or action
- [COUNTER] — A counterargument or alternative interpretation
- [PATTERN] — A generalizable lesson for similar situations
- [QUESTION] — Something that needs validation

Think freely. Don't worry about length. The compression pass will extract what matters."""

    expand_user = f"""Analyze this retail media attribution data thoroughly. Use the markers to highlight key points.

{json.dumps(input_context, indent=2)}

Consider:
- What patterns would a veteran strategist notice?
- What would competitors argue, and are they right?
- What are the second-order effects?
- What assumptions might be wrong?
- What did we learn that applies beyond this case?"""

    start_time = time.time()
    
    expand_response = client.messages.create(
        model=model,
        max_tokens=4000,
        system=expand_system,
        messages=[{"role": "user", "content": expand_user}]
    )
    
    expansion_text = expand_response.content[0].text
    expand_time = time.time() - start_time
    
    # Pass 2: Compression
    compress_system = """You are in COMPRESSION mode. Extract decision-relevant content from the analysis.

Output JSON only with this schema:
{
  "headline": "string, max 12 words",
  "confidence": float,
  "insights": [{"insight": "max 20 words", "evidence": "the number", "confidence": float}],
  "risks": [{"risk": "max 15 words", "severity": "critical|high|medium", "mitigation": "max 15 words"}],
  "counterarguments": [{"counter": "max 20 words", "validity": "valid|partial|weak", "response": "max 15 words"}],
  "recommendation": {"action": "max 25 words", "contingent_on": ["blockers"]},
  "canonical_pattern": {"pattern": "max 25 words", "applicable_when": "max 20 words"}
}

Rules:
- Max 5 insights, 3 risks, 2 counterarguments
- Preserve specific numbers from [EVIDENCE] markers
- Preserve [PATTERN] content for canonical_pattern
- Drop hedging language ("it's worth noting", "importantly")
- Drop redundant restatements
- Output valid JSON only, no markdown"""

    compress_user = f"""Compress this analysis to decision-relevant output only:

{expansion_text}"""

    compress_start = time.time()
    
    compress_response = client.messages.create(
        model=model,
        max_tokens=800,
        system=compress_system,
        messages=[{"role": "user", "content": compress_user}]
    )
    
    compress_time = time.time() - compress_start
    
    return {
        "pass_1_output": expansion_text,
        "pass_1_tokens": expand_response.usage.output_tokens,
        "pass_1_time": expand_time,
        "pass_2_output": compress_response.content[0].text,
        "pass_2_tokens": compress_response.usage.output_tokens,
        "pass_2_time": compress_time,
        "total_tokens": expand_response.usage.output_tokens + compress_response.usage.output_tokens,
        "total_time": expand_time + compress_time,
        "model": model,
        "timestamp": datetime.now().isoformat()
    }


def main():
    if not HAS_ANTHROPIC:
        print("Please install anthropic: pip install anthropic")
        return
    
    # Check for API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Please set ANTHROPIC_API_KEY environment variable")
        return
    
    client = Anthropic()
    base_path = Path(__file__).parent
    
    # Load input context — use raw data without pre-computed insights
    input_context = load_input_context(base_path / "data/input_context_raw.json")
    
    print("=" * 60)
    print("STRATEGY AGENT VERBOSITY EXPERIMENT")
    print("=" * 60)
    print(f"Started: {datetime.now().isoformat()}\n")
    
    # Experiment A: Verbosity comparison
    print("=== Experiment A: Verbosity Comparison ===\n")
    
    specs = {
        "v1_dense": (500, base_path / "agents/v1_dense.yaml"),
        "v2_moderate": (1500, base_path / "agents/v2_moderate.yaml"),
        "v3_verbose": (3500, base_path / "agents/v3_verbose.yaml")
    }
    
    results_a = {}
    for name, (max_tokens, spec_path) in specs.items():
        print(f"Running {name}...", end=" ", flush=True)
        try:
            spec = load_agent_spec(spec_path)
            result = run_agent(client, spec, input_context, max_tokens)
            results_a[name] = result
            
            # Save output
            output_path = base_path / f"outputs/exp_a_verbosity/{name}_output.json"
            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
            
            print(f"✓ ({result['output_tokens']} tokens, {result['elapsed_seconds']:.1f}s)")
        except Exception as e:
            print(f"✗ Error: {e}")
            results_a[name] = {"error": str(e)}
    
    print()
    
    # Experiment B: Two-pass
    print("=== Experiment B: Two-Pass Architecture ===\n")
    
    print("Running two-pass (expand → compress)...", end=" ", flush=True)
    try:
        spec = load_agent_spec(base_path / "agents/two_pass_architecture.yaml")
        two_pass_result = run_two_pass(client, spec, input_context)
        
        output_path = base_path / "outputs/exp_b_twopass/two_pass_output.json"
        with open(output_path, 'w') as f:
            json.dump(two_pass_result, f, indent=2)
        
        print(f"✓ (P1: {two_pass_result['pass_1_tokens']} → P2: {two_pass_result['pass_2_tokens']} tokens)")
    except Exception as e:
        print(f"✗ Error: {e}")
        two_pass_result = {"error": str(e)}
    
    print()
    
    # Summary
    print("=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)
    print()
    print("Experiment A - Single Pass:")
    print("-" * 40)
    print(f"{'Agent':<15} {'Tokens':>8} {'Time':>8}")
    print("-" * 40)
    for name, result in results_a.items():
        if "error" not in result:
            print(f"{name:<15} {result['output_tokens']:>8} {result['elapsed_seconds']:>7.1f}s")
        else:
            print(f"{name:<15} {'ERROR':>8}")
    
    print()
    print("Experiment B - Two Pass:")
    print("-" * 40)
    if "error" not in two_pass_result:
        print(f"Pass 1 (expand):   {two_pass_result['pass_1_tokens']:>6} tokens, {two_pass_result['pass_1_time']:.1f}s")
        print(f"Pass 2 (compress): {two_pass_result['pass_2_tokens']:>6} tokens, {two_pass_result['pass_2_time']:.1f}s")
        print(f"Total:             {two_pass_result['total_tokens']:>6} tokens, {two_pass_result['total_time']:.1f}s")
        print(f"Compression ratio: {two_pass_result['pass_1_tokens'] / two_pass_result['pass_2_tokens']:.1f}x")
    else:
        print("ERROR")
    
    print()
    print(f"Outputs saved to: {base_path / 'outputs'}")
    print(f"\nNext: Run evaluation with: python eval/evaluate.py")


if __name__ == "__main__":
    main()
