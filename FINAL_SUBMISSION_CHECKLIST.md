# Final Submission Checklist — ResponseLens (UCS503P)

This checklist tracks all remaining placeholders and manual verification steps prior to final university submission and repository push.

## 1. Student & Course Metadata Placeholders

- [ ] Confirm official `@thapar.edu` email address for **Keshav Batla** (`1024170374`; git commits use `batlakeshav@gmail.com`) in `project-report-final/main.tex` and `journals/1024170374-keshav-batla/index.md`.
- [ ] Confirm official `@thapar.edu` email address and exact legal name spelling (`Diviyanshu` vs `Diviyansh/`) for Roll No. `1024170335` in `project-report-final/main.tex` and `journals/1024170335-diviyanshu/index.md`.
- [ ] Confirm full legal name and official `@thapar.edu` email address for **Gurshant** (`1024170270`) in `project-report-final/main.tex` and `journals/1024170270-gurshant/index.md`.
- [ ] Confirm Lab Instructor / Evaluator name in `project-report-final/main.tex` (currently set to template default `Dr. Raghav B. Venkataramaiyer`).

## 2. Live Deployment URLs & Verification Placeholders

- [ ] Fill in live **Vercel Frontend URL** in `project-report-final/main.tex`, `docs/deployment.md`, and `README.md`.
- [ ] Fill in live **Render Backend URL** in `project-report-final/main.tex`, `docs/deployment.md`, and `README.md`.
- [ ] Smoke-test `GET <backend-url>/api/health` (`{"status":"ok"}`) and run a full four-panel workflow on the live Vercel URL.
- [ ] Verify public privacy in production: confirm `GET <backend-url>/api/history` returns `HTTP 403` without `X-History-Token` and anonymous requests are not persisted (`ALLOW_PUBLIC_PERSISTENCE=false`).

## 3. Recompilation & Repository Push

- [ ] After filling in student emails and live URLs in `project-report-final/main.tex`, recompile `project-report-final/main.pdf` using `latexmk -pdf main.tex` (or two passes of `pdflatex main.tex`).
- [ ] Review all generated deliverables in `project-report-final/`, `journals/`, `docs/`, `mkdocs.yml`, and `README.md`, then commit and push to GitHub when ready.
- [ ] Verify the pre-existing unstaged deletion of `project-report-prototype-stage/EVALUATION_CHECKLIST.md` (either restore via `git checkout -- project-report-prototype-stage/EVALUATION_CHECKLIST.md` or confirm intentional removal).
