# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Strategy Agent Verbosity Experiment: Tests whether output quality degrades with tighter verbosity constraints and whether two-pass architecture (expand then compress) preserves insight density better than single-pass constrained output.

## Experiment Architecture

### Four Test Conditions
1. `v1_dense` - ~400 tokens, JSON only (minimal verbosity)
2. `v2_moderate` - ~1000 tokens, JSON + rationale
3. `v3_verbose` - ~2500 tokens, structured prose
4. `two_pass` - Expand to ~4000 tokens, compress to ~600

### Hypothesis
Two-pass should match v3_verbose insight coverage at v1_dense token count - best of both worlds.

## Running Commands

### Setup
```bash
# Install dependencies
pip install anthropic

# Set API key (required)
export ANTHROPIC_API_KEY="your_key_here"
```

### Create Test Folders
```bash
# Setup individual test folders (blind experiment - uses templates/CLAUDE.md)
python setup_test_folders.py --data-source ./data

# Or specify custom output location
python setup_test_folders.py --data-source ./data --output-root "/custom/path"
```

### Run Experiment
```bash
# Execute all agent variations (requires input_context_raw.json in data/)
python run_experiment.py

# Evaluate results
python eval/evaluate.py
```

### Expected Outputs
- Single-pass results: `outputs/exp_a_verbosity/{agent}_output.json`
- Two-pass results: `outputs/exp_b_twopass/two_pass_output.json`
- Evaluation scores: `eval/results.json`

### Prerequisites
- `data/input_context_raw.json` must exist with raw data (not pre-computed insights)
- Output directories created automatically by run_experiment.py

## Directory Structure

```
agents/                    # Agent specification YAML files
  v1_dense.yaml           # Minimal verbosity spec (~400 tokens)
  v2_moderate.yaml        # Moderate verbosity spec (~1000 tokens)
  v3_verbose.yaml         # High verbosity spec (~2500 tokens)
  two_pass_architecture.yaml  # Two-pass expand->compress spec

data/
  input_context_raw.json  # Required: raw data for run_experiment.py
  example/                # Example data structure (see README)

eval/
  evaluate.py             # Scoring script - checks insight coverage, actionability, etc.
  rubric.yaml            # Weighted evaluation criteria with decision thresholds

outputs/                  # Created by run_experiment.py (gitignored)
  exp_a_verbosity/       # Single-pass results
  exp_b_twopass/         # Two-pass results

templates/                # Agent specs + CLAUDE.md for test folder setup
```

## Key Architecture Concepts

### Experiment Flow
1. **run_experiment.py**: Runs all 4 agent specs against raw data, saves outputs to `outputs/`
2. **eval/evaluate.py**: Scores outputs using rubric.yaml criteria, generates composite scores
3. **Comparison**: Determines which verbosity level optimizes insight coverage vs token efficiency

### Agent Specification Format
Agent specs define:
- `role`: Brief description of analyst function
- `constraints`: Token limits, format requirements (json_only, freeform, etc.)
- `input_schema`: Expected data structure
- `output_schema`: Required output format with field constraints (max_words, max_items)

### Critical Data Notes
- Input must be **raw data** without pre-computed insights
- Agents calculate metrics from raw data
- Evaluation checks if insights were **derived** vs pre-loaded

### Two-Pass Architecture
**Pass 1 (Expansion)**: Unrestricted analysis with insight markers
- Uses tags: `[INSIGHT]`, `[EVIDENCE]`, `[RISK]`, `[COUNTER]`, `[PATTERN]`, `[QUESTION]`
- Target: ~4000 tokens
- Purpose: Deep thinking without constraints

**Pass 2 (Compression)**: Extract decision-relevant content
- Input: Pass 1 expansion text
- Preserve: All `[EVIDENCE]` numbers, `[PATTERN]` generalizations
- Drop: Hedging, redundancy, context restating
- Target: ~600 tokens
- Output: Structured JSON

### Evaluation Rubric (weighted scoring)
1. **Insight Coverage** (30%): Did agent derive key findings from raw data?
2. **Actionability** (25%): Clear recommendation with blockers and timeline?
3. **Evidence Density** (20%): Specific numbers cited per 1000 tokens?
4. **Counterargument Rigor** (15%): Addressed what competitors could claim?
5. **Compression Efficiency** (10%): Insight score per 100 tokens?

**Composite Score Interpretation**:
- >=0.85: Excellent - ready for stakeholder use
- 0.70-0.85: Good - minor gaps
- 0.50-0.70: Adequate - significant gaps
- <0.50: Poor - missing critical elements

See eval/rubric.yaml for detailed checklist and eval/evaluate.py for implementation

## Development Notes

### Adding New Agent Specs
1. Create YAML in `agents/` directory
2. Define `constraints.max_output_tokens` and `output_schema`
3. Add to `run_experiment.py` specs dict
4. Update evaluation criteria in `eval/rubric.yaml` if needed

### Modifying Evaluation
Edit `eval/evaluate.py`:
- `check_insight_coverage()`: Regex patterns for key insights
- `check_actionability()`: Recommendation quality checks
- `check_counterarguments()`: Competitive narrative assessment
- Composite score weights: Adjust category importance

### Manual Testing Protocol
See EXPERIMENT_PROTOCOL.md for standardized prompt sequence when manually testing agents in isolated test folders.

Test folders created by setup_test_folders.py use **templates/CLAUDE.md** (blind experiment version) to avoid contaminating results with full experiment context.

## Decision Criteria Post-Experiment

Automated in eval/evaluate.py comparison section:

**If two_pass composite > v2_moderate + 0.1**: Adopt two-pass for complex analyses (worth extra API call)

**If v1_dense composite > 0.75**: Use dense format for routine decisions (save tokens)

**If v3_verbose insight <= v2_moderate + 0.05**: Moderate verbosity is ceiling (don't allow expansion)

**If two_pass loses >20% insights vs expansion**: Tune compression prompt (preserve more markers)

## Next Steps After Experiment

1. **If two-pass wins**: Integrate into Strategy Layer C as default reasoning architecture
2. **Tune compression prompts**: Test different priorities (stakeholder, risk, action-focused)
3. **Test generalization**: Run same specs on different datasets
4. **Pattern extraction**: Use canonical insights from outputs to populate pattern library
