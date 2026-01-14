# Strategy Agent Verbosity Experiment - Standardized Protocol

## Overview

This experiment tests whether tighter output constraints lose critical insights, and whether two-pass (expand then compress) preserves quality at lower token counts.

**Four test conditions:**
1. `v1_dense` - ~400 tokens, JSON only
2. `v2_moderate` - ~1000 tokens, JSON + rationale
3. `v3_verbose` - ~2500 tokens, structured prose
4. `two_pass` - Expand to ~4000, compress to ~600

---

## Test Folder Structure

Each test folder should contain ONLY:

```
test_v1_dense/
├── data/
│   └── [your raw data files]
├── AGENT_SPEC.yaml          # Copy of v1_dense.yaml renamed
└── CLAUDE.md                # Project memory (see templates/)
```

**What to INCLUDE in test folders:**
- `/data/` - Your raw data files
- `AGENT_SPEC.yaml` - The specific agent spec for that test condition
- `CLAUDE.md` - Standardized project memory (from templates/)

**What to EXCLUDE from test folders:**
- Other agent specs (only include the one being tested)
- Previous analysis outputs
- The evaluation scripts (those stay in the main experiment folder)
- Any markdown files with prior conclusions

---

## Standardized Prompt Sequence

Run these prompts IN ORDER in each test folder. Copy-paste exactly.

### Prompt 1: Initialize
```
/init
```

### Prompt 2: Set Context (after /init completes)
```
Read the CLAUDE.md for project context and AGENT_SPEC.yaml for output requirements.

The data folder contains raw data files for analysis.

Do not execute any code yet. Confirm you understand:
1. The data structure and what metrics are available
2. The output format specified in AGENT_SPEC.yaml
3. Any constraints on output length
```

### Prompt 3: Analyze Data
```
Analyze the data and provide your assessment.

From the data files, calculate relevant metrics and identify:
- Key performance indicators
- Comparisons between segments/groups
- Data quality issues or anomalies
- Actionable recommendations

Follow the output format in AGENT_SPEC.yaml exactly. Do not exceed the token constraints specified.
```

### Prompt 4: Save Output
```
Save your analysis to /output/analysis.json (if JSON format) or /output/analysis.md (if prose format).

Include a brief /output/meta.json with:
- Timestamp
- Agent spec version used
- Approximate output token count
- Any constraints you had to work within
```

---

## Post-Experiment: Collect Results

After running all 4 conditions:

1. Create results folder structure:
```
strategy_agent_experiment/
├── results/
│   ├── v1_dense/
│   │   ├── analysis.json
│   │   └── meta.json
│   ├── v2_moderate/
│   │   ├── analysis.json
│   │   └── meta.json
│   ├── v3_verbose/
│   │   ├── analysis.md
│   │   └── meta.json
│   └── two_pass/
│       ├── pass_1_expansion.md
│       ├── analysis.json
│       └── meta.json
```

2. Copy each test folder's `/output/` contents to the corresponding results subfolder

3. Run evaluation:
```bash
python eval/evaluate.py
```

---

## Two-Pass Special Instructions

For the `two_pass` test condition, use this modified Prompt 3:

### Prompt 3a: Expand (Two-Pass Only)
```
EXPANSION PASS: Analyze the data thoroughly. Think freely.

Use these markers to tag important content:
- [INSIGHT] - Non-obvious observations
- [EVIDENCE] - Specific calculated metrics (show your math)
- [RISK] - Data quality issues or presentation risks
- [COUNTER] - What alternative interpretations exist
- [PATTERN] - Generalizable lessons

Do not constrain your output length. Save to /output/pass_1_expansion.md
```

### Prompt 3b: Compress (Two-Pass Only)
```
COMPRESSION PASS: Read /output/pass_1_expansion.md and compress to the JSON schema in AGENT_SPEC.yaml.

Rules:
- Max 600 tokens
- Preserve all [EVIDENCE] numbers exactly
- Preserve [PATTERN] content for canonical insights
- Drop hedging language and redundant restatements
- Output valid JSON only

Save to /output/analysis.json
```

---

## Evaluation Criteria

The evaluation script checks:

1. **Insight Discovery** (30%) - Did it derive key findings from raw data?
2. **Actionability** (25%) - Clear recommendation with blockers and timeline?
3. **Evidence Density** (20%) - Specific numbers cited per 1000 tokens?
4. **Counterargument Rigor** (15%) - Addressed alternative interpretations?
5. **Compression Efficiency** (10%) - Insight score per 100 tokens?

---

## Expected Outcomes

| Condition | Tokens | Expected Insight Coverage | Expected Efficiency |
|-----------|--------|---------------------------|---------------------|
| v1_dense | ~400 | 60-75% | HIGH |
| v2_moderate | ~1000 | 75-90% | MEDIUM |
| v3_verbose | ~2500 | 85-95% | LOW |
| two_pass | ~600 final | 80-95% | HIGH |

**Hypothesis:** Two-pass should match v3_verbose coverage at v1_dense token count.
