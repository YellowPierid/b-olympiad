# Phylogeny Blindspot Weaver: Implementation Plan

## 1. Project Overview
A targeted web application designed to track and debug phylogenetic tree construction errors. The MVP is strictly constrained to text-based tree data input and simple SVG outputs, explicitly excluding complex image uploads within the main study loop.

## 2. Technical Stack & Architecture
* **Environment:** Python backend (FastAPI/Flask) optimized for vibe coding in VS Code.
* **Database:** PostgreSQL for robust relational tracking of users, past papers, and error schemas.
* **AI Engine:** Claude-powered `agent.py` acting as the reasoning engine to evaluate user submissions against ground-truth JSON data.

## 3. Database Schema (`models.py`)
To enable cohort benchmarking and the "AI Magic Moment," the database must track error lineage.

* **`Users` Table:** * `id` (UUID), `cohort_group` (String), `created_at` (Timestamp).
* **`PastPapers` Table:** * `id` (UUID), `source_year` (String), `topic_tags` (Array), `ground_truth_json` (JSONB - populated via BioOcrPlan).
* **`Submissions` Table:** * `id` (UUID), `user_id` (F-Key), `paper_id` (F-Key), `user_tree_input` (Text), `error_category` (String), `timestamp` (Timestamp).

## 4. The Reasoning Engine (`agent.py`)
The logic flow that powers the step-level critique using an interleaving mechanic.

1.  **Ingest:** Receives the user's text-based tree attempt and the `ground_truth_json` from the database.
2.  **Compare:** Parses the user's attempt and identifies topological deviations from the true tree.
3.  **Categorize:** Assigns a specific `error_category` (e.g., "Outgroup Misidentified", "Sister Taxa Swapped").
4.  **Output:** Generates the written critique and side-by-side SVG representations of the correct vs. flawed tree.

## 5. The Magic Moment (Drill Generator)
* **Trigger:** When a user reaches 10 logged attempts in the `Submissions` table.
* **Execution:** Queries the user's most frequent `error_category`.
* **Generation:** Synthesizes a custom 'evolutionary reasoning chain' drill, interleaving phylogeny and popgen retrieval with peer-comparisons (e.g., 'Fix this like top 10% of your cohort').