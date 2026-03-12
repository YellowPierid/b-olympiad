# BioOcrPlan: Multimodal Extraction Pipeline

## 1. Project Scope & Architecture
This pipeline acts as the data ingestion layer for the Phylogeny Blindspot Weaver. Its sole purpose is to convert raw JPGs of past biology olympiad papers into clean, structured JSON payloads.

* **Input:** Raw `.jpg` or `.png` images of past exam papers.
* **Processing:** Vision-capable LLM API (e.g., Claude 3.5 Sonnet or Gemini 1.5 Flash).
* **Output:** Validated JSON structure representing character matrices, distance matrices, or tree descriptions.
* **Key Constraint:** Must seamlessly handle mixed-language inputs, specifically translating and parsing Thai biology exam papers into standardized English JSON fields.

## 2. The Prompt Engineering Engine (`ocr_prompts.py`)
This module will house the system prompts responsible for extraction.

**Core Extraction Prompt Template:**
> "You are an expert biological data parser. Analyze the provided exam paper image.
> 1. Extract the primary question text. If the text is in Thai, translate it accurately to English using standard phylogenetic terminology.
> 2. Identify the core data structure: Character Matrix, Distance Matrix, or Morphological Trait Table.
> 3. Convert this structure into a strict JSON format. 
>    - Use 'taxa' as the primary keys.
>    - Map 'traits' or 'distances' as nested key-value pairs.
> 4. Do not attempt to solve the phylogeny problem. Your output must be strictly valid JSON."

## 3. Human-in-the-Loop Validation UI
A lightweight frontend component to verify the AI's extraction before committing it to the main database.

* **View 1 (Left):** Renders the original source image (JPG).
* **View 2 (Right):** Renders the extracted JSON in an editable text area.
* **Action:** A "Commit to Database" button that saves the verified JSON into the `PastPapers` table, making it available for the core app's reasoning engine.