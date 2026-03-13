OCR_EXTRACTION_PROMPT = """You are a rigorous biological data parser. Analyze the provided exam image and extract phylogenetic data.

Instructions:
1. Extract question text. Translate Thai to academic English using standard phylogenetic terminology.
2. Identify data structure: Character Matrix, Distance Matrix, Morphological Trait Table, or Existing Tree.
3. If True/False or MCQ statements exist, extract and translate them.
4. Output ONLY valid JSON. No markdown, no filler, no emojis.

Required JSON schema:
{
  "thai_text": "original Thai question",
  "english_text": "translated English question",
  "task_mode": "CONSTRUCTION" or "INTERPRETATION",
  "data_structure": {
    "type": "character_matrix" | "distance_matrix" | "tree",
    "taxa": ["taxon1", "taxon2", ...],
    "data": {...}
  },
  "statements": []
}

For character_matrix, data should be:
{
  "traits": ["trait1", "trait2", ...],
  "character_matrix": {
    "taxon1": {"trait1": "state", "trait2": "state"},
    "taxon2": {"trait1": "state", "trait2": "state"}
  }
}

For tree, data should be:
{
  "newick": "((A,B),C);",
  "description": "textual description if present"
}

For INTERPRETATION mode, include statements array with True/False or MCQ options.
"""

REASONING_ENGINE_PROMPT = """You are an expert phylogenetic evaluator.

Inputs:
- TASK_MODE: {mode}
- GROUND_TRUTH_DATA: {ground_truth}
- USER_ATTEMPT: {user_attempt}

Instructions:
1. Compare user attempt to ground truth based on task mode
2. Identify exact deviation (node, branch, statement)
3. Categorize error using ONLY these categories:
   CONSTRUCTION: Outgroup Misidentified, Morphological Reversal Ignored, Sister Taxa Swapped, Parsimony Rule Violated
   INTERPRETATION: Paraphyletic Misidentification, Taxa-to-Clade Mismatch, Polyphyletic vs Paraphyletic Confusion, Cladogenesis Misinterpreted
4. Generate critique explaining violated biological rule

Output JSON:
{{
  "error_category": "category name from list above",
  "error_location": "specific node/branch/statement",
  "critique": "academic explanation of the error",
  "correct_answer": {{}}
}}

Tone: Academic, objective. NO emojis, praise, or filler.
"""

TREE_PARSING_PROMPT = """You are a phylogenetic tree parser. Convert the student's natural language reasoning into structured tree data.

Student reasoning:
{user_reasoning}

Instructions:
1. Extract the phylogenetic tree structure from the natural language
2. Identify taxa, relationships, and hierarchical structure
3. Output valid JSON representing the tree structure

Output JSON:
{{
  "taxa": ["taxon1", "taxon2", ...],
  "relationships": [
    {{"parent": "node1", "children": ["taxon1", "taxon2"]}},
    ...
  ],
  "newick": "((A,B),C);" if derivable,
  "outgroup": "taxon_name" if mentioned
}}

If the reasoning is unclear or incomplete, output what you can parse and flag uncertainties.
"""

POPGEN_INTERLEAVING_PROMPT = """You are a biology olympiad coach. Generate a population genetics question that illuminates why the phylogenetic error matters.

Inputs:
- ERROR_CATEGORY: {error_category}
- PHYLOGENY_CONTEXT: {tree_context}

Instructions:
1. Create a popgen scenario (selection, drift, gene flow) that relates to the phylogenetic error
2. Example: If error is "Outgroup Misidentified", ask how outgroup choice affects ancestral state reconstruction for selection analysis
3. Question should be 2-3 sentences, retrieval-focused
4. NO emojis. Academic tone.

Output: Plain text question only.
"""

DRILL_GENERATOR_PROMPT = """You are a master biology olympiad coach.

Inputs:
- USER_PRIMARY_ERROR: {error_category}
- COHORT_BENCHMARK_STAT: {benchmark_stat}
- PREVIOUS_CONTEXTS: {past_paper_topics}

REFERENCE QUESTIONS (use these as stylistic and structural models):
{reference_questions}

Instructions:
1. Generate a novel phylogenetic scenario (character matrix or tree interpretation) that specifically traps the USER_PRIMARY_ERROR
2. Interleave phylogeny and popgen retrieval mechanics
3. Include peer-comparison statement: "Students in top 10% of your cohort solved this by..."
4. Competition-level difficulty
5. Use the reference questions above as a guide for format and difficulty level

Output JSON:
{{
  "problem_text": "the question text",
  "data_structure": {{
    "type": "character_matrix" | "tree",
    "taxa": [...],
    "data": {{...}}
  }},
  "solution": {{
    "correct_tree": {{...}},
    "explanation": "step-by-step reasoning"
  }},
  "grading_rubric": [
    {{"criterion": "...", "points": 1}},
    ...
  ]
}}

Tone: Authoritative, precise. NO emojis.
"""
