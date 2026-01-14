#!/usr/bin/env python3
"""
Setup script to create test folders for the verbosity experiment.

Run this from the cannon-experiment directory:
    python setup_test_folders.py --data-source ./data

This will create test folders in Documents root:
    test_v1_dense/
    test_v2_moderate/
    test_v3_verbose/
    test_two_pass/

Each with the correct structure and agent spec.
"""

import argparse
import shutil
from pathlib import Path


def create_test_folder(name: str, agent_spec: str, data_source: Path, experiment_root: Path, output_root: Path):
    """Create a single test folder with correct structure."""

    folder = output_root / f"test_{name}"
    
    # Clean if exists
    if folder.exists():
        shutil.rmtree(folder)
    
    # Create structure
    (folder / "data" / "AMC").mkdir(parents=True)
    (folder / "data" / "Jupyter_Notebooks").mkdir(parents=True)
    (folder / "output").mkdir(parents=True)

    # Copy agent spec
    spec_source = experiment_root / "templates" / f"{agent_spec}.yaml"
    if spec_source.exists():
        shutil.copy(spec_source, folder / "AGENT_SPEC.yaml")
    else:
        print(f"Warning: {spec_source} not found")

    # Copy CLAUDE.md from templates (blind experiment version)
    claude_source = experiment_root / "templates" / "CLAUDE.md"
    if claude_source.exists():
        shutil.copy(claude_source, folder / "CLAUDE.md")
    else:
        print(f"Warning: {claude_source} not found - test folder will not have CLAUDE.md")
    
    # Copy data if provided
    if data_source and data_source.exists():
        # Copy AMC xlsx files
        amc_source = data_source / "AMC"
        if amc_source.exists():
            for f in amc_source.glob("*.xlsx"):
                shutil.copy(f, folder / "data" / "AMC" / f.name)
        
        # Copy notebooks
        nb_source = data_source / "Jupyter_Notebooks"
        if nb_source.exists():
            for f in nb_source.glob("*.ipynb"):
                shutil.copy(f, folder / "data" / "Jupyter_Notebooks" / f.name)
    
    print(f"Created: {folder}")


def main():
    parser = argparse.ArgumentParser(description="Setup test folders for verbosity experiment")
    parser.add_argument("--data-source", type=Path, help="Path to data folder with AMC/ and Jupyter_Notebooks/")
    parser.add_argument("--output-root", type=Path,
                        default=Path(r"C:\Users\AustinSalter\OneDrive - Onestone\Documents"),
                        help="Root directory for test folders (default: Documents root)")
    args = parser.parse_args()

    # Experiment root is where this script lives
    experiment_root = Path(__file__).parent.resolve()
    output_root = args.output_root.resolve()

    # Test conditions and their agent specs
    conditions = {
        "v1_dense": "v1_dense",
        "v2_moderate": "v2_moderate",
        "v3_verbose": "v3_verbose",
        "two_pass": "two_pass_architecture"
    }

    print(f"Experiment root: {experiment_root}")
    print(f"Creating test folders in: {output_root}\n")

    for name, spec in conditions.items():
        create_test_folder(name, spec, args.data_source, experiment_root, output_root)

    print(f"\nDone! Test folders created in: {output_root}")
    print("\nNext steps:")
    print("1. Copy your data to each test folder's /data/ if not done automatically")
    print("2. cd into each test folder and run /init")
    print("3. Follow the prompts in EXPERIMENT_PROTOCOL.md")
    print("\nNOTE: Each test folder uses templates/CLAUDE.md (blind experiment version)")
    print("      The main cannon-experiment/CLAUDE.md contains full context")


if __name__ == "__main__":
    main()
