# YeneGebeya Defect Tracking Guide & Log

- **Task ID:** `E6`
- **Owner:** Zufan Fekadie (QA Lead)
- **Release Gate (`NFR-RE-01`):** `v1.0` shall have **0 open Critical defects**.

---

## 1. Severity Levels

| Severity | GitHub Label | Definition | Release Impact |
| --- | --- | --- | --- |
| **Critical** | `sev:critical` | Data loss/corruption, broken transaction atomicity, auth/security/privacy bypass (e.g., email exposed, non-owner edit, double-accept succeeds), app crash blocking a Must flow. | **Blocks release (`NFR-RE-01`)** |
| **High** | `sev:high` | Major **Must** feature broken with no easy workaround (e.g., cannot submit exchange offer, image upload rejects valid JPG). | Fix before release candidate |
| **Medium** | `sev:medium` | Feature works with a workaround, or a **Should/Could** requirement fails, or noticeable UI defect at `360px`. | Fix if time allows |
| **Low** | `sev:low` | Minor cosmetic issue, typo, or spacing glitch. | Optional / backlog |

## 2. Recommended Status Workflow

`New` -> `Triaged` -> `In Progress` -> `Ready for Retest` -> `Closed` (or `Won't Fix` / `Duplicate`)

## 3. GitHub Issue Bug Report Template

Copy this into a new GitHub Issue when logging a defect:

```markdown
### Summary
<One-line description of the bug>

- **Task / Module:** `<e.g., E2 / exchanges>`
- **Requirement ID:** `<e.g., FR-EX-05>`
- **Severity:** `Critical | High | Medium | Low`
- **Environment:** `<Docker local / Render + Vercel, browser, viewport>`
- **Commit / Branch:** `<branch or sha>`

### Steps to Reproduce
1. ...
2. ...
3. ...

### Expected Result
<What the SRS / OpenAPI contract requires>

### Actual Result
<What happened instead, including HTTP status & JSON error envelope if API>

### Evidence
<Screenshot, response payload, or pytest output>
```

---

## 4. Defect Log

| Defect ID | GitHub # | Module / Req ID | Severity | Summary | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- |
| DEF-001 | _TBD_ | _TBD_ | _TBD_ | _No defects logged yet_ | _TBD_ | _Open_ |
