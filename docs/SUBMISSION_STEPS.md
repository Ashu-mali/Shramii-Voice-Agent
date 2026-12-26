# Final submission steps for Ashvini

The project and video are ready. On 26 December the candidate successfully completed steps 1 and 2; the recorded real DB and cloud trace results are included. The commands remain useful to reproduce the verification before submission. Do not send your API key to anyone.

## 1. Start the real database version

Extract the ZIP. Open Command Prompt in the ShramiiVoiceAgent directory. Open Docker Desktop, wait for its Linux engine, then run:

~~~cmd
powershell -ExecutionPolicy Bypass -File .\Setup.ps1
docker compose ps
~~~

Open http://localhost:8085. Check the status reads PostgreSQL + MongoDB · MOCK.

Run real database acceptance (resets only this mock database):

~~~cmd
powershell -ExecutionPolicy Bypass -File .\Verify.ps1
~~~

Expected summary: 10 cases passed, 10 Mongo documents, 8 human-review documents, duplicate slot constraint passed, 1 waiting-list assignment, 2 confirmed/ready schedule rows. The verifier saves the actual results to docs/real_database_results.json. The supplied current real database evidence records the candidate's actual successful PostgreSQL and MongoDB Docker run. The original emulator evidence is retained for provenance.

## 2. Generate the two LangSmith traces

Sign in at https://smith.langchain.com/, create an API key and add it to your local .env (LANGSMITH_API_KEY), enable LANGSMITH_TRACING=true. Run:

~~~cmd
docker compose up -d --force-recreate app
docker compose exec -T app python -m scripts.langsmith_traces --share
docker compose cp app:/app/docs/langsmith_trace_links.json docs/langsmith_trace_links.json
~~~

Open the generated links to confirm one successful and one failed run. Only mock data is shared. Keep .env private. If the script reports an upload error, resolve the authentication/network issue before submission.

## 3. Review and publish

Read README.md and docs/INTERVIEW_GUIDE.md. Ensure you can rerun the scenarios, explain how PostgreSQL prevents duplicate slots, describe exact FAQ retrieval, opt-out and human handoff. AI coding tools are allowed by the assignment; be honest about assistance.

Create a repository on your own GitHub account named Shramii-Voice-Agent. Use the access level the recruiter permits. If unsure whether the assignment is confidential, use private and invite the reviewer or request permission for public access. Start with an empty repo (no generated README).

~~~cmd
git init
git add .
git status --short
git commit -m "Build Shramii repair visit voice agent"
git branch -M main
git remote add origin https://github.com/Ashu-mali/Shramii-Voice-Agent.git
git push -u origin main
~~~

Check .env, runtime/, .venv/ and database volumes are not committed. The demo video is included at docs/demo.mp4; submit it separately if the portal requires a video. The diagrams, tests, SQL and JSONL examples are included. Verify GitHub Actions instead of assuming CI passed.

## 4. What to send

- Repository URL
- docs/demo.mp4 (3 minutes, synthetic narration with actual screenshots of the running simulator)
- Two genuine share URLs from docs/langsmith_trace_links.json
- docs/Design_Diagrams.pdf (flow and one-page integration design), docs/TEST_RESULTS.md and data/training_examples.jsonl if separate attachments requested

Never claim a cloud LangSmith trace or real MongoDB result until you have verified it. Full marks are determined by the reviewer, not guaranteed by the test count.
