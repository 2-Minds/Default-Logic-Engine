# Default Logic Engine

A Python desktop application for constructing, managing, and reasoning over **first-order default logic theories** using Reiter's Default Logic.

## Overview

Default Logic Engine is a desktop workbench that allows users to define first-order default theories, compute their Reiter extensions, and investigate the logical consequences of those theories.

The application combines logical representation, automated reasoning, semantic evaluation, and theory management within a graphical interface developed using Tkinter.

Users can enter facts and default rules through a textual syntax, generate extensions, inspect reasoning traces, and manage different versions of their theories.

## Features

### 1. Theory Management

- Create and edit default theories.
- Add and remove facts and default rules.
- Save and reload theories.
- Maintain version history.
- Compare and restore previous versions.

### 2. Classical Reasoning

- Check the consistency of knowledge bases.
- Verify classical logical entailment.
- Perform first-order reasoning using resolution.
- Support unification, factoring, equality resolution, and paramodulation.

### 3. Default Reasoning

- Generate Reiter extensions.
- Explore theories with multiple possible extensions.
- Inspect the defaults applied during extension construction.
- View step-by-step reasoning traces.

### 4. Extension Validation

- Check whether a user-provided candidate satisfies the conditions required to be a Reiter extension.
- Display the results of individual validation checks.

### 5. Consequence Checking

Determine the logical consequences of a theory using different reasoning approaches:

- **Classical entailment:** Determine whether a formula logically follows from the initial facts of a theory.
- **Skeptical consequence:** Determine whether a formula is entailed by every extension.
- **Credulous consequence:** Determine whether a formula is entailed by at least one extension.

### 6. Semantic Evaluation

- Define finite first-order interpretations.
- Specify domains, constant mappings, function mappings, and predicate mappings.
- Evaluate formulas and theories under user-defined interpretations.

## Architecture

The application follows a layered architecture that separates the graphical interface, application logic, logical representation, and reasoning algorithms.

| Layer | Responsibility |
|---|---|
| GUI | User interaction and presentation |
| Controllers | Coordinate interface actions |
| Services | Manage application-level operations |
| Storage | Handle serialization and persistence of theories and related data |
| Parsing & Validation | Convert textual expressions into logical objects and validate them |
| Logical Representation | Define terms, formulas, clauses, defaults, theories, and extensions |
| Reasoning Engine | Implement classical inference, default reasoning, and semantic evaluation |

This separation keeps the reasoning algorithms independent of the graphical interface.

## Technologies

- **Python** — Main programming language.
- **Tkinter** — Graphical user interface.
- **JSON** — Theory serialization and persistence.
- **First-Order Logic** — Logical representation and classical reasoning.
- **Reiter's Default Logic** — Non-monotonic reasoning and extension computation.

## Installation

1. Make sure Python 3 is installed.
2. Install the required dependencies:

```
pip install -r requirements.txt
```

## Running the Application

From the project root directory:

```bash
python -m src.app
```

The application window should open, providing access to the different workspaces.

## Usage

A typical workflow consists of the following steps:

1. **Create or select a theory:** Start a new theory or open an existing one.
2. **Define the theory:** Enter facts and default rules in the Theory Workspace.
3. **Generate extensions:** Execute the default reasoning engine to compute the possible extensions.
4. **Inspect results:** Examine the generated extensions, applied defaults, and construction traces.
5. **Validate an extension:** Check whether a user-provided candidate satisfies the conditions required to be a Reiter extension.
6. **Query consequences:** Use the Consequence Checker to investigate classical, skeptical, and credulous consequences.
7. **Evaluate interpretations:** Define a finite interpretation and evaluate formulas or theories under it.
8. **Manage versions:** Save modifications, compare previous versions, or restore an earlier state.

## Application Modules

The graphical interface is organized into seven main pages:

| Page | Description |
|---|---|
| Theory Workspace | Create and edit facts and default rules |
| Reasoning Results | Display extensions and construction traces |
| Consequence Checker | Investigate logical consequences |
| Interpretations | Define and evaluate finite interpretations |
| Extension Validator | Validate candidate extensions |
| Active Theories | Browse and select available theories |
| History | Compare and restore previous theory versions |

## Limitations

The application has several computational and implementation limitations:

- **Exponential extension search:** Candidate enumeration may examine up to \(2^n\) subsets of ground defaults, where \(n\) is the number of ground defaults.
- **First-order proof search:** First-order entailment is semi-decidable. Some proof searches may not terminate within the available computational resources.
- **Equality reasoning:** The current paramodulation implementation does not use term ordering, which may increase the number of generated clauses.
- **Interpretation execution:** User-defined interpretations are executed as Python source code and are not sandboxed. Running untrusted interpretation code may therefore be unsafe.

## Authors

Developed as an academic project by:

- **Leticia**
- **Dima**

Department of Artificial Intelligence and Data Science  
USTHB – University of Science and Technology Houari Boumediene, Algeria.