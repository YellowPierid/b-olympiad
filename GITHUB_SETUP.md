# GitHub Repository Setup Instructions

Your local repository is ready. Follow these steps to create and connect to GitHub.

---

## Step 1: Create Repository on GitHub

1. Go to https://github.com/new
2. Fill in the details:
   - **Repository name:** `phylogeny-blindspot-weaver` (or your preferred name)
   - **Description:** Biology Olympiad phylogenetics training system with AI-powered error detection and progressive feedback
   - **Visibility:** Choose Public or Private
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)

3. Click "Create repository"

---

## Step 2: Connect Your Local Repository

After creating the repository on GitHub, run these commands:

```bash
# Add the remote repository
git remote add origin https://github.com/YellowPierid/phylogeny-blindspot-weaver.git

# Verify the remote was added
git remote -v

# Push your code to GitHub
git push -u origin master
```

**Note:** Replace `phylogeny-blindspot-weaver` with your chosen repository name if different.

---

## Step 3: Verify Upload

1. Refresh your GitHub repository page
2. You should see all 32 files uploaded
3. Check that README.md displays correctly on the main page

---

## Repository Structure on GitHub

```
phylogeny-blindspot-weaver/
├── README.md                    ← Main documentation (will display on GitHub)
├── QUICKSTART.md                ← Quick setup guide
├── FOR_YELLOW.md                ← Architecture deep dive
├── IMPLEMENTATION_PROGRESS.md   ← Current status and decisions
├── app.py                       ← Flask application
├── requirements.txt             ← Python dependencies
├── templates/                   ← HTML templates
├── static/                      ← Static files
└── ...
```

---

## Optional: Set Up Repository Details on GitHub

After pushing, enhance your repository:

### Add Topics
Click "⚙️ Settings" or the gear icon next to "About" and add topics:
- `biology`
- `olympiad`
- `phylogenetics`
- `education`
- `ai`
- `flask`
- `openrouter`

### Edit Description
Add a description:
> Biology Olympiad phylogenetics training system with AI-powered error detection, progressive feedback, and personalized drill generation

### Add Website (Optional)
If you deploy to Heroku/Railway, add the live URL

---

## Security Checklist Before Pushing

✓ `.env` file is in `.gitignore` (credentials not uploaded)
✓ `.env.example` is included (template for others)
✓ No API keys in code
✓ Default passwords documented in README only

**IMPORTANT:** Never commit your actual `.env` file with API keys!

---

## Collaboration Setup

If you want others to contribute:

1. Go to repository Settings → Collaborators
2. Add collaborators by GitHub username
3. They can clone with:
   ```bash
   git clone https://github.com/YellowPierid/phylogeny-blindspot-weaver.git
   cd phylogeny-blindspot-weaver
   ```

---

## Future Updates Workflow

When you make changes:

```bash
# Check what changed
git status

# Stage specific files
git add app.py models.py

# Or stage all changes
git add .

# Commit with message
git commit -m "Add SVG tree diff rendering"

# Push to GitHub
git push
```

---

## Current Commit Info

**Commit hash:** 78f67d7
**Files:** 32 files, 3,541 insertions
**Message:** Initial commit: Phylogeny Blindspot Weaver MVP

This commit includes the complete Phase 1 and Phase 2 implementation.

---

## Recommended README Badges

After pushing, you can add badges to README.md:

```markdown
![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![Flask](https://img.shields.io/badge/flask-3.0.0-green.svg)
![PostgreSQL](https://img.shields.io/badge/postgresql-14+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)
```

---

## Next Steps

1. Create repository on GitHub (Step 1 above)
2. Copy the remote URL from GitHub
3. Run the commands in Step 2
4. Verify upload in Step 3
5. Share the repository URL with collaborators or testers

Your repository will be at:
**https://github.com/YellowPierid/phylogeny-blindspot-weaver**
