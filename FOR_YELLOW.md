# FOR_YELLOW.md - Understanding the Phylogeny Blindspot Weaver

A plain-language guide to the architecture, decisions, and lessons learned.

---

## What This Project Does

Imagine you're training for the Biology Olympiad and keep making the same mistake in phylogenetic tree problems - maybe you always misidentify the outgroup, or swap sister taxa. Normal practice platforms just tell you "wrong" and move on. This system is different.

**The Phylogeny Blindspot Weaver** is a smart training system that:
1. Learns your specific error patterns
2. Generates custom problems designed to trap your exact weakness
3. Uses progressive feedback to force you to think, not just memorize
4. Interleaves phylogeny with population genetics to show you why the error matters

It's like having a coach who knows exactly where you're struggling and creates targeted drills to fix it.

---

## The Big Picture Architecture

This is a dual-mode web application with two completely different user flows:

### Instructor Mode: Building the Problem Database
Think of instructors as content curators. They have stacks of old biology olympiad exams (often in Thai) with phylogenetic tree questions. Manually typing these into a database would be tedious and error-prone.

Instead, instructors:
1. Upload batch images of exam pages
2. An AI (vision-capable LLM) reads the image, extracts the phylogenetic data, and translates Thai to English
3. The instructor reviews and validates the extracted JSON in a split-screen interface
4. Validated problems get stored in PostgreSQL for students to practice

**Why this matters:** OCR for scientific diagrams is hard. Character matrices, distance tables, and tree structures need precise extraction. By having a human-in-the-loop validation step, we get the speed of AI with the accuracy of expert review.

### Student Mode: Deliberate Practice with AI Feedback
Students don't just click multiple choice answers. They write natural language explanations of their phylogenetic reasoning.

Here's the flow:
1. Student picks a problem from the database
2. Reads the translated question (with original image for context)
3. Writes a paragraph explaining: "I think taxon C is the outgroup because... and the tree should be ((A,B),C) because..."
4. An AI parses their natural language into a structured tree representation
5. Another AI compares it to the ground truth and identifies the exact error category
6. **Progressive disclosure kicks in:**
   - First attempt: "Your error category is: Outgroup Misidentified" - that's it, go think
   - Second attempt: Full solution, annotated diff, and detailed critique
7. In the background, a third AI generates a population genetics question related to their error
8. After 10 submissions, the system generates custom drill problems targeting their most frequent mistake

**Why natural language?** Because real phylogenetic reasoning is verbal. You explain why you chose an outgroup, why certain taxa are sisters, why your tree is most parsimonious. Multiple choice can't capture this.

**Why progressive disclosure?** First-attempt full solutions create dependency - students stop thinking and just wait for the answer. Making them confront the error category first forces active learning.

---

## Technical Stack Decisions

### Why pgvector for Drill Generation?

Phase 2 added RAG (Retrieval-Augmented Generation) to drill creation. When the system generates a personalized drill for a student, it first retrieves the 3 most semantically similar past exam papers from the database and injects them into the prompt as reference examples.

Here is why this matters: a zero-shot prompt asking an LLM to "generate a hard phylogeny question" produces generic, mediocre output. But a prompt that says "here are three real Thai biology olympiad questions at this difficulty level — now generate something in this style targeting this specific error" produces competition-quality material.

The retrieval works like this:
- Each past paper is converted to a 1536-dimension vector using OpenAI's `text-embedding-3-small` model. Think of this as reducing the entire semantic meaning of a question down to a point in a very high-dimensional space.
- When generating a drill, the student's error category and reasoning text are also embedded into the same space.
- pgvector finds the past papers whose vectors are closest (cosine distance) to the query vector — these are the most contextually relevant reference questions.
- The top 3 are injected into the drill generation prompt.

**Why pgvector instead of a separate vector database (Pinecone, Weaviate, Chroma)?**
We already have PostgreSQL. Adding a separate vector DB means another service to run, another connection to manage, another potential point of failure. pgvector is a PostgreSQL extension — it lives inside the same database, uses the same connection pool, and participates in the same transactions. For the scale we are operating at (hundreds of papers, not millions), it is more than fast enough.

**Why `text-embedding-3-small` and not a local model?**
Local embedding models (sentence-transformers) require either a GPU or are slow on CPU. For an instructor triggering a one-time batch embed of 50-100 papers, a fast API call is simpler and the cost is negligible (~$0.0001 for 100 papers).

**The Docker port conflict lesson:** On this machine, both a native Windows PostgreSQL 18.3 and a Docker pgvector container tried to occupy port 5432. The native service won. The solution was to run the Docker container on port 5433 and update DATABASE_URL. The lesson: when using Docker on Windows alongside native services, always verify which process is actually serving your target port with `netstat -an | findstr <port>`.

---

### Why Flask?
We need a simple web server with session-based auth and database access. Flask is minimal, well-documented, and doesn't require a build step. For an MVP serving 10-100 users, it's perfect.

**Lesson:** Don't over-engineer. We don't need React, TypeScript, GraphQL, microservices, or Kubernetes. A single Python file with routes is fine.

### Why PostgreSQL?
We're storing JSON documents (phylogenetic data structures) alongside relational data (users, submissions). PostgreSQL's JSONB support gives us the best of both worlds - structured queries for users/submissions, flexible schema for phylogenetic trees.

**Alternative considered:** MongoDB for pure document storage. But we need relational integrity (foreign keys for user_id -> submission -> paper) and ACID transactions. Postgres wins.

### Why OpenRouter instead of direct OpenAI/Anthropic?
OpenRouter is an LLM gateway that gives you access to multiple models with one API key. We use:
- **Qwen-VL** (vision model) for OCR - cheaper than GPT-4V
- **Llama-3.1-70B** for reasoning/grading - open source, strong logic, cost-effective

By routing through OpenRouter, we can swap models without changing code. If Qwen gets expensive, switch to a different vision model in config.py.

**Cost reality:** Each student submission costs ~$0.01 (parsing + grading + popgen generation). For 1000 submissions, that's $10. Completely viable for a small training cohort.

### Why Tailwind CSS from CDN?
No build step, no node_modules, no webpack. Just include the CDN script tag and use utility classes. For an instructor/student portal with minimal UI, this is perfect.

**Tradeoff:** File size is larger than a purged build. But we're not optimizing for milliseconds of load time - we're optimizing for developer velocity.

### Why ete3 for phylogenetic trees?
ete3 is the standard Python library for phylogenetics. It can:
- Parse Newick format trees
- Render trees as SVG
- Annotate nodes with custom styles

When we show students the "diff" between their tree and the correct tree, we use ete3 to generate side-by-side SVGs with error nodes highlighted in red.

**Not yet implemented in MVP:** The SVG diff generation. That's a Phase 2 feature. For now, students see JSON structures. Good enough to test the core logic.

---

## Data Flow: From Image to Feedback

Let me walk you through a complete cycle with a concrete example.

### Instructor Uploads an Exam Image

The image shows a Thai biology olympiad question:
```
(Thai text): จากตารางลักษณะต่อไปนี้ สร้างต้นไม้วิวัฒนาการ
(Table showing):
Taxa: A, B, C, D
Trait 1: 0, 1, 1, 0
Trait 2: 0, 0, 1, 1
```

**Step 1: Image Upload**
- Instructor selects the file, clicks "Upload and Process"
- Flask saves it to `static/uploads/20240312_143022_exam.jpg`

**Step 2: LLM OCR Extraction**
- `ocr_pipeline.py` calls OpenRouter with Qwen-VL
- Prompt: "Extract phylogenetic data from this image. Translate Thai to English. Output JSON only."
- LLM returns:
```json
{
  "thai_text": "จากตารางลักษณะต่อไปนี้ สร้างต้นไม้วิวัฒนาการ",
  "english_text": "Construct a phylogenetic tree from the following character matrix:",
  "task_mode": "CONSTRUCTION",
  "data_structure": {
    "type": "character_matrix",
    "taxa": ["A", "B", "C", "D"],
    "data": {
      "traits": ["Trait 1", "Trait 2"],
      "character_matrix": {
        "A": {"Trait 1": "0", "Trait 2": "0"},
        "B": {"Trait 1": "1", "Trait 2": "0"},
        "C": {"Trait 1": "1", "Trait 2": "1"},
        "D": {"Trait 1": "0", "Trait 2": "1"}
      }
    }
  },
  "statements": []
}
```

**Step 3: Validation UI**
- Instructor sees split screen: image left, JSON right
- They notice the AI got trait names wrong ("Trait 1" should be "Wing Morphology")
- Edit JSON directly in textarea
- Click "Commit to Database"

**Step 4: Database Storage**
- Creates a `PastPaper` record with:
  - `original_thai_text`: Thai question
  - `translated_english_text`: English translation
  - `ground_truth_json`: The validated character matrix
  - `task_mode`: CONSTRUCTION
  - `original_image_path`: Path to uploaded image

Now students can practice this problem.

### Student Submits an Answer

**Step 1: Student Reasoning**
Student writes:
```
I think A is the outgroup because it has all 0s. B and C are sister taxa
because they both have Trait 1 = 1. D is separate. My tree is (((B,C),D),A).
```

**Step 2: Natural Language Parsing**
- `llm_client.parse_tree_description()` calls Llama-3.1-70B
- Prompt: "Parse this reasoning into structured tree data"
- Returns:
```json
{
  "taxa": ["A", "B", "C", "D"],
  "outgroup": "A",
  "relationships": [
    {"parent": "node1", "children": ["B", "C"]},
    {"parent": "root", "children": ["node1", "D", "A"]}
  ],
  "newick": "(((B,C),D),A);"
}
```

**Step 3: Grading**
- `llm_client.grade_submission()` compares parsed tree to ground truth
- Ground truth tree (from character state analysis): `((A,D),(B,C))`
- Student tree: `(((B,C),D),A)`
- LLM identifies error: "Student correctly identified B,C as sister group, but misidentified A as outgroup. A and D should be sister group based on shared ancestral states."
- Returns:
```json
{
  "error_category": "Outgroup Misidentified",
  "error_location": "Taxon A incorrectly placed as outgroup",
  "critique": "The outgroup is defined by plesiomorphic (ancestral) character states. Both A and D have Trait 1 = 0, making them a clade, not A as the outgroup. Trait 2 shows A=0, D=1, but this is a derived state in D within the A+D clade.",
  "correct_answer": {"newick": "((A,D),(B,C));"}
}
```

**Step 4: Feedback Display**
- This is the student's first attempt
- Show only: "Error Category: Outgroup Misidentified"
- Hide the critique and correct tree
- Student must retry to get full feedback

**Step 5: Popgen Interleaving**
- Background task: `llm_client.generate_popgen_question()`
- Prompt: "Create a population genetics question related to 'Outgroup Misidentified' error in phylogeny"
- Returns: "In ancestral state reconstruction for detecting selective sweeps, how does misidentifying the outgroup affect your inference of derived vs. ancestral alleles? Consider a case where the true outgroup has allele A, but you incorrectly use an ingroup taxon with allele G."
- This gets saved to `Submission.popgen_question_text` and displayed to the student

### After 10 Submissions: Custom Drill Generation

**Step 1: Error Pattern Analysis**
- Student has 10 submissions
- Error categories: Outgroup Misidentified (6x), Sister Taxa Swapped (3x), Parsimony Rule Violated (1x)
- Primary error: Outgroup Misidentified (60%)

**Step 2: Cohort Benchmark**
- Student is in cohort "10-20" (10-20 submissions)
- Query: How many students in this cohort made the same error?
- Result: "68% of students in the 10-20 submission band made Outgroup Misidentified errors"

**Step 3: Drill Generation**
- `llm_client.generate_drill()` gets:
  - Error category: Outgroup Misidentified
  - Cohort stat: "68% of peers made this error"
  - Past topics: ["parsimony", "cladistics", "morphological traits"]
- LLM creates a new character matrix specifically designed to trap outgroup identification errors
- Example: Taxa with misleading plesiomorphic states that look like synapomorphies
- Returns problem JSON + solution JSON + grading rubric

**Step 4: Instructor Review Queue**
- Drill appears in instructor's pending review list
- Instructor checks if the problem is scientifically valid
- Approves or rejects
- Only approved drills appear in student's drill list

**Why instructor review?** AI can generate nonsense. We need a quality gate.

---

## Error Category System

This is the pedagogical core. The 12 error categories map to real phylogenetic misconceptions:

### Construction Mode Errors
These happen when students build trees from character matrices.

1. **Outgroup Misidentified**
   - Symptom: Placing an ingroup taxon as the outgroup
   - Root cause: Confusing plesiomorphy with apomorphy
   - Real example: "Species A has feathers, so it's the outgroup" (wrong - feathers are derived)

2. **Sister Taxa Swapped**
   - Symptom: Correct tree topology but wrong sister group pairing
   - Root cause: Misreading which taxa share synapomorphies
   - Real example: Grouping dolphins with fish instead of mammals

3. **Morphological Reversal Ignored**
   - Symptom: Tree doesn't account for character state reversals
   - Root cause: Assuming all 0s are ancestral, all 1s are derived
   - Real example: Wingless insects that evolved from winged ancestors

4. **Parsimony Rule Violated**
   - Symptom: Choosing a tree with more steps than the most parsimonious one
   - Root cause: Not minimizing character state changes
   - Real example: ((A,C),(B,D)) when ((A,B),(C,D)) requires fewer steps

### Interpretation Mode Errors
These happen when students analyze existing trees.

5. **Paraphyletic Misidentification**
   - Symptom: Calling a paraphyletic group monophyletic
   - Root cause: Not recognizing excluded descendants
   - Real example: "Reptiles" excluding birds (paraphyletic)

6. **Polyphyletic vs Paraphyletic Confusion**
   - Symptom: Mixing up the two types of non-monophyletic groups
   - Root cause: Weak understanding of clade definitions
   - Real example: Calling "warm-blooded animals" paraphyletic (it's polyphyletic)

7. **Taxa-to-Clade Mismatch**
   - Symptom: Incorrectly mapping taxa to clades in tree diagrams
   - Root cause: Misreading tree structure
   - Real example: "A and B are in the same clade" when they're in sister clades

8. **Cladogenesis Misinterpreted**
   - Symptom: Wrong inference about speciation events
   - Root cause: Confusing node depth with divergence time
   - Real example: "A and B diverged recently because they're on adjacent branches" (topology ≠ time)

**Why these categories matter:** They map to the National/International Biology Olympiad rubrics. These are the errors that lose points in competition.

---

## Progressive Disclosure: The Pedagogical Trick

Standard practice platforms show the answer immediately. This creates **passive learning** - students just read solutions without thinking.

Progressive disclosure forces **active learning** by withholding information:

**Attempt 1: Error Category Only**
- Student sees: "Outgroup Misidentified"
- No solution, no explanation, no hints
- Forces them to:
  1. Re-read the problem
  2. Identify which taxon they called the outgroup
  3. Reconsider the character states
  4. Try again with corrected reasoning

**Attempt 2+: Full Solution**
- Show the correct tree
- Show the annotated diff highlighting their error
- Show the critique explaining the biological principle they violated
- Show the population genetics connection

**Why this works:** Retrieval practice. The act of struggling to recall the correct approach strengthens memory. Research shows this is more effective than re-reading solutions.

**The risk:** Students get frustrated and quit. That's why we give the error category - it's a scaffolded hint, not total silence.

---

## Database Schema Deep Dive

### Users Table
```sql
id: UUID (not integer - harder to enumerate accounts)
username: unique identifier
password_hash: bcrypt hash (never store plaintext)
role: 'instructor' or 'student' (controls access)
cohort_group: '0-10', '10-20', '20-50', '50+' (for peer comparison)
```

**Design choice:** Cohort is cumulative submission count, not accuracy. Why? Because accuracy resets per problem, but volume shows persistence. We want to compare "you've done 15 problems, here's how 15-problem peers performed on this error."

### PastPapers Table
```sql
ground_truth_json: JSONB (not TEXT)
```

**Why JSONB?** PostgreSQL can index and query inside JSON. We can do:
```sql
SELECT * FROM past_papers WHERE ground_truth_json->'task_mode' = '"CONSTRUCTION"';
```

This lets us filter problems by data structure type without parsing JSON in Python.

### Submissions Table
```sql
parsed_tree_structure: JSONB (student's tree)
error_category: ENUM (constrained to 12 categories)
critique_text: TEXT (persisted AI feedback)
popgen_question_text: TEXT (persisted interleaving question)
popgen_generated: BOOLEAN (flag for async completion)
```

**Why persist AI feedback?** API calls cost money. If a student revisits their submission, we don't want to regenerate the same critique. Store it once.

**Why BOOLEAN flag for popgen?** The popgen question generation happens in the background (in MVP, it's inline, but in production it would be async). The flag lets the frontend know when to stop polling.

### Drills Table
```sql
instructor_review_status: 'pending' | 'approved' | 'rejected'
reviewed_by: foreign key to Users (audit trail)
```

**Why manual approval?** AI-generated drill problems can be nonsense. Example: "Construct a tree where all taxa are equally related" (impossible). We need a human sanity check before showing it to students.

---

## LLM Prompting Strategy

This system uses **four different LLM prompts** for four different tasks. Each is carefully designed.

### 1. OCR Extraction Prompt (Qwen-VL)
**Goal:** Extract structured phylogenetic data from exam images.

**Key constraints:**
- "Output ONLY valid JSON. No markdown, no filler, no emojis."
  - Why? LLMs love to wrap JSON in ```json code blocks. We strip those.
- "Translate Thai to academic English using standard phylogenetic terminology."
  - Why? Preserve scientific accuracy. "ต้นไม้วิวัฒนาการ" → "phylogenetic tree", not "evolution tree"
- Explicit JSON schema in prompt
  - Why? Without a schema, LLMs invent random field names

**Failure mode:** LLM hallucinates data not in the image. **Mitigation:** Instructor validation catches this.

### 2. Natural Language Parsing Prompt (Llama-3.1-70B)
**Goal:** Convert student's verbal reasoning into structured tree data.

**Key constraints:**
- "If the reasoning is unclear or incomplete, output what you can parse and flag uncertainties."
  - Why? Students write messy explanations. Partial parsing is better than total failure.
- Output includes `newick` field for tree representation
  - Why? Newick is the standard format for phylogenetic trees. Makes comparison easier.

**Failure mode:** Student writes "I think A and B are related" (too vague). **Mitigation:** LLM outputs `{"taxa": ["A", "B"], "relationships": [], "uncertain": true}` and grading flags it as incomplete reasoning.

### 3. Grading Prompt (Llama-3.1-70B)
**Goal:** Compare student tree to ground truth and categorize error.

**Key constraints:**
- "Categorize error using ONLY these categories: ..." (list all 12)
  - Why? Without this, LLM invents categories like "Incorrect Topology" (too vague)
- "Generate critique explaining violated biological rule"
  - Why? Students need to know WHY their tree is wrong, not just that it's wrong
- "Tone: Academic, objective. NO emojis, praise, or filler."
  - Why? LLMs default to cheerleader mode ("Great try!"). We want scientific rigor.

**Failure mode:** LLM identifies the wrong error category. **Mitigation:** We could add few-shot examples to the prompt (not in MVP).

### 4. Popgen Interleaving Prompt (Llama-3.1-70B)
**Goal:** Generate a population genetics question related to the phylogenetic error.

**Key constraints:**
- "Create a popgen scenario (selection, drift, gene flow) that relates to the phylogenetic error"
  - Why? Forces connection between phylogeny and population genetics (IBO topic integration)
- "Question should be 2-3 sentences, retrieval-focused"
  - Why? Not a multi-part problem, just a retrieval cue to connect concepts

**Example output:** "In a study of selective sweeps in Drosophila, you use the sister species D. simulans as an outgroup. If you misidentify D. melanogaster as the outgroup instead, how would this affect your reconstruction of ancestral allele frequencies?"

**Pedagogical goal:** Show students that phylogenetic errors cascade into population genetics mistakes.

---

## Authentication & Security

This is a teaching system, not a bank. Security is "good enough" for an instructor + students cohort.

### Session-Based Auth
- User logs in, Flask stores `user_id` in session cookie
- Session cookie is signed with `SECRET_KEY` (prevent tampering)
- `@login_required` decorator checks for `user_id` in session
- `@instructor_only` decorator checks `role == 'instructor'`

**What this prevents:**
- Students can't access `/instructor/upload` routes
- Instructors can't impersonate students
- No one can access the system without credentials

**What this doesn't prevent:**
- Session hijacking if `SECRET_KEY` leaks (mitigation: use a strong random key)
- CSRF attacks (mitigation: could add Flask-WTF, but out of scope for MVP)
- SQL injection (mitigation: SQLAlchemy ORM parameterizes queries)

### Password Hashing
- Passwords are hashed with `bcrypt` (industry standard)
- Salt is generated per-user (prevents rainbow table attacks)
- Password hashes are stored in database, never plaintext

**Why bcrypt?** It's slow by design. Brute-force attacks take forever.

### No OAuth (Yet)
OAuth (Google/Microsoft login) would be nice for institutional deployments, but adds complexity. For an MVP with 10 users, username/password is fine.

**Future improvement:** Add OAuth for scalability.

---

## Testing Strategy

We have three layers of testing:

### 1. Unit Tests (Not Yet Implemented)
**What to test:**
- `ocr_pipeline.validate_ground_truth()` - schema validation logic
- `llm_client.parse_tree_description()` - JSON parsing
- Database model methods (e.g., `User.query.filter_by()`)

**Why not implemented?** Time constraint for MVP. But the structure is there - each function is small and testable.

### 2. Integration Tests (Not Yet Implemented)
**What to test:**
- Full student workflow: login → select problem → submit answer → get feedback
- Full instructor workflow: upload image → validate JSON → commit to DB

**Tool:** Flask's test client. You can simulate POST requests without running a browser.

### 3. Manual Verification (The MVP Approach)
**Checklist:**
- Create instructor account, log in
- Upload 5 exam images
- Validate extracted JSON
- Commit to database
- Create student account, log in
- Submit intentionally wrong answer
- Verify error category shown (attempt 1)
- Retry, verify full solution shown (attempt 2)
- Make 10 submissions, verify drill generation

**Why manual?** For an MVP with 1-2 users, manual testing is faster than writing automated tests.

---

## Lessons Learned & Pitfalls

### Pitfall 1: LLMs Are Not Deterministic
**Problem:** Same image, same prompt, different JSON output.

**Example:**
- First call: `{"task_mode": "CONSTRUCTION"}`
- Second call: `{"task_mode": "construction"}`

**Fix:** Normalize in code. `task_mode.upper()` before saving to database.

**Lesson:** Never trust LLM output formatting. Always validate and normalize.

### Pitfall 2: Session Data Is Ephemeral
**Problem:** Instructor uploads 10 images, validates 5, closes browser. Session lost, needs to re-upload.

**Fix:** Store pending extractions in database, not session. Use a `pending_extractions` table with `instructor_id` and `status` field.

**Status in MVP:** Not fixed yet. Document this limitation.

### Pitfall 3: PostgreSQL Array Type on Windows
**Problem:** `db.ARRAY(db.String)` doesn't work on SQLite (for local dev).

**Fix:** Always use PostgreSQL, even for development. Don't mix databases.

**Lesson:** Database-specific features (JSONB, arrays) lock you into that database. Accept it.

### Pitfall 4: Image Upload Size Limits
**Problem:** High-res exam scans can be 10MB+. Default Flask limit is 16MB.

**Fix:** Set `MAX_CONTENT_LENGTH = 50 * 1024 * 1024` in config.

**Lesson:** Always test with realistic data. Don't assume small files.

### Pitfall 5: Async Popgen Generation Blocks Feedback
**Problem:** Generating popgen question takes 3-5 seconds. User waits.

**Fix in MVP:** Run inline. It's okay to wait 5 seconds.

**Fix in Production:** Use Celery or Redis queue. Background task, poll for completion.

**Lesson:** MVP can be synchronous. Optimize later.

---

## What Good Engineering Looks Like

This project demonstrates several engineering principles:

### 1. **Separation of Concerns**
- `models.py` - database schema only
- `llm_client.py` - LLM API calls only
- `ocr_pipeline.py` - image processing logic only
- `app.py` - routes and business logic only

**Why this matters:** If we switch from OpenRouter to OpenAI, we only edit `llm_client.py`. If we add new database fields, we only edit `models.py`.

### 2. **Human-in-the-Loop for AI**
- Instructor validates OCR extractions before committing
- Instructor approves AI-generated drills before students see them

**Why this matters:** AI is a tool, not a replacement for human judgment. The system augments instructors, doesn't replace them.

### 3. **Progressive Enhancement**
- MVP: JSON diff instead of annotated SVG trees
- Phase 2: Add ete3 SVG rendering
- Phase 3: Add real-time collaboration

**Why this matters:** Ship something that works, then make it better. Don't wait for perfect.

### 4. **Configuration Over Hardcoding**
- LLM model names in `config.py`, not scattered in code
- Database URL in `.env`, not hardcoded
- Error categories in database ENUM, not strings

**Why this matters:** Easy to swap models, change databases, add new error types.

### 5. **Fail Loudly**
- LLM errors return `{"error": "..."}` instead of silently failing
- Flash messages show `[ERROR]`, `[SUCCESS]`, `[WARN]` prefixes
- No silent data loss - validation catches bad JSON

**Why this matters:** When things break, you know immediately. No silent corruption.

---

## What's Implemented (Phase 2)

### RAG-Powered Drill Generation (DONE)
Past papers are embedded with OpenAI `text-embedding-3-small` and stored as 1536-dimension vectors in pgvector. When generating a drill, the 3 most semantically similar papers are retrieved and injected into the prompt as stylistic reference. This produces competition-quality output instead of generic AI boilerplate.

New routes:
- `/instructor/rebuild-embeddings` — batch embed all unembedded papers
- `/student/drills` — list of all drills generated for the student
- `/student/drill/<id>` — drill detail with "Reveal Solution" toggle

### Student Drill UI (DONE)
The feedback page now shows a drill preview immediately after submission. Students can navigate to their full drill list and work through problems with a client-side reveal button (no extra server round-trip).

---

## What's Next (Phase 3 Ideas)

### SVG Tree Diff Rendering
Use ete3 to generate side-by-side trees with error nodes highlighted. Currently we show JSON - functional but not visual.

### Async Popgen Generation
Move popgen question generation to a background queue. Use Redis + Celery or just Python `threading.Thread` for simplicity.

### Cohort Analytics Dashboard
Show instructors:
- Error frequency heatmap (which errors are most common?)
- Cohort comparison (how do 0-10 students compare to 10-20?)
- Individual student progress tracking

### Spaced Repetition
Resurface problems based on forgetting curve. If a student got "Outgroup Misidentified" error 2 weeks ago, show them another outgroup problem.

### ivfflat Index for Scale
Once there are 1000+ papers, add an approximate nearest-neighbor index for faster similarity search:
```sql
CREATE INDEX ON past_papers USING ivfflat (embedding_vector vector_cosine_ops) WITH (lists = 100);
```
Run this after the initial batch embedding. Not needed until the paper count grows.

---

## Final Thoughts

This system is not just a practice platform - it's a **pedagogical intervention**. The key insight is:

**Generic practice doesn't fix specific weaknesses.**

If you keep misidentifying outgroups, doing 100 random phylogeny problems won't help. You need problems designed to trap that exact error, with feedback that explains the underlying principle.

The magic happens when:
1. AI identifies your error pattern
2. AI generates a custom drill targeting that weakness
3. Instructor validates the drill (quality gate)
4. You practice with progressive disclosure (forces thinking)
5. Interleaving connects phylogeny to population genetics (deeper understanding)

This is what good educational technology looks like: **AI as a force multiplier for human teachers, not a replacement.**

---

## How to Think Like a Good Engineer

Throughout this project, you'll notice:
- **No premature optimization** - We use inline popgen generation, not a message queue (yet)
- **No over-abstraction** - No "TreeParserInterface" or "AbstractOCRPipeline"
- **No speculative features** - No "what if we want to support DNA sequences?" (we don't)
- **Clear error messages** - `[ERROR] LLM API timeout` not `Error: 500`
- **Documentation first** - README explains setup before you read code
- **Explicit is better than implicit** - Error categories are ENUMs, not free text

Good engineering is about **solving the problem in front of you** with the simplest tool that works.

This project could have been:
- A React SPA with GraphQL backend
- Microservices with Kubernetes
- NoSQL with Elasticsearch
- WebSockets for real-time updates

But none of that was necessary. Flask + PostgreSQL + Tailwind CSS works.

**The lesson:** Complexity is a cost. Only pay it when the benefit is clear.

---

End of FOR_YELLOW.md
