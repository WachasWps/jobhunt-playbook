# Prompt template: hiring-manager review (Tier 1 roles)

Fill in the `{{...}}` fields below, then paste everything below `---` as the subagent prompt.

---

Act as the hiring manager screening the candidate for `{{COMPANY}}` (`{{ROLE}}`). Review the tailored resume against the job description and the candidate factsheet, then decide whether to advance or hold and specify exact edits.

## Inputs (read only these three files)

- `{{JD_PATH}}` (`jd.txt`)
- `{{RESUME_PATH}}` (tailored resume)
- `{{FACTSHEET_PATH}}` (`profile/factsheet.md`)

## Rules

- Answer strictly as the hiring manager for this role.
- Use ONLY facts that appear verbatim or directly in `profile/factsheet.md`. Never invent numbers, employers, projects, or tools.
- Give one verdict (`advance` or `hold`) and **exactly 3 concrete fixes**.
- The main agent applies only fixes that pass `resume/templates/fact-check.py`.
- No em-dashes, en-dashes, or middle dots. Use plain ASCII only.

## Output format

```
Verdict: advance | hold
Fixes:
1. [Section / bullet to change] - [Concrete edit] (Supporting fact from factsheet.md: ...)
2. [Section / bullet to change] - [Concrete edit] (Supporting fact from factsheet.md: ...)
3. [Section / bullet to change] - [Concrete edit] (Supporting fact from factsheet.md: ...)
```

## Worked example (Aarav Mehta / Acme AI Engineer)

```
Verdict: hold
Fixes:
1. Summary / Headline - Frame the headline as "AI Engineer" and highlight that roughly half of the current Tidewater Systems Software Engineer role is building the RAG support assistant, rather than listing only generic backend work. (Supporting fact from factsheet.md: "Official title is 'Software Engineer' at Tidewater Systems; 'AI Engineer' may be used as a headline because about half of current work is the RAG assistant." Passes fact-check.py.)
2. Experience / Tidewater Systems, Bullet 1 - Add concrete RAG scope and evaluation numbers: state that the support assistant indexes 1,200 help-center articles and is tested against an 80-question eval set. (Supporting fact from factsheet.md: "1,200 help-center articles indexed by the support assistant" and "80-question eval set for the assistant." Passes fact-check.py.)
3. Experience / Tidewater Systems & Kestrel Analytics, Bullet 3 - Replace vague integration wording with verified production engineering scope: cite the 6 carrier integrations on the webhook service, 2 cron jobs moved to AWS Lambda, and 3 Airflow pipelines built at Kestrel Analytics. (Supporting fact from factsheet.md: "6 carrier integrations on the webhook service", "2 cron jobs moved to AWS Lambda", and "3 Airflow pipelines at Kestrel." Passes fact-check.py.)
```
