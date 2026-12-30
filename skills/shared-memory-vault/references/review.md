# Review the Vault

Use this when the user asks for a review, asks what they have forgotten, or asks what has stalled. It runs only when asked.

1. Run the script with this skill's absolute path. It only reads the Vault.

   ```bash
   python3 "<skill path>/scripts/vault.py" review --vault "<Vault path>"
   ```

   It lists the last 7 days of work, projects with no entry for more than 14 days, open goals nobody has touched for that long, decisions with no reason, facts in dispute, decisions based on a fact that changed, and broken links. Use `--days` if the user wants a different limit. If Python is unavailable, read the project notes and check the same things.
2. Write `reviews/YYYY-MM-DD.md` with today's date, and link it under `## Reviews` in `Index.md`. If today's page exists, update it. Include every item the script found and add none of your own. Leave out empty sections.

   ```markdown
   # Review, YYYY-MM-DD

   ## Done this week

   ## Needs attention

   ## Questions
   ```

3. Under Questions, ask at most three, each answerable in a sentence. Choose the ones whose answers clear up the most. For example: "Harbor has been quiet for 40 days. Is it paused?"
4. Give the user a short summary and the questions. Don't mark anything paused, done or dropped, settle a dispute, or fill in a reason, until they answer. Then update the notes they answered for.
