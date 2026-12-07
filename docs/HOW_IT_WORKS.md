# FirstNote — How Everything Works (Simple English + Marathi Guide)

> हा guide तुला संपूर्ण **FirstNote** app सोप्या **English + Marathi** मध्ये समजावून सांगतो — जेणेकरून तुला interview / viva मध्ये प्रत्येक file, API, database collection, आणि design decision आत्मविश्वासाने defend करता येईल.

---

## 1. Big Picture (पूर्ण App एका नजरेत — 10 Lines + Diagram)

1. **FirstNote** हे एक cold-outreach web app आहे जे engineering students ना **83 real Indian startups** च्या founders शी genuine, fact-based email द्वारे connect व्हायला मदत करते.
2. Student प्रथम आपला **CV (PDF/DOCX)** upload करतो आणि एक छोटा questionnaire भरतो.
3. App त्यातून फक्त खरे facts काढतो (LLM किंवा zero-key regex ने), दोन वेगळ्या भागात दाखवतो (**From your CV** आणि **From your answers**), आणि student ने **Confirm** करेपर्यंत matching चालू करत नाही.
4. Confirm केल्यावर **deterministic Python engine** (LLM नाही!) प्रत्येक founder ला 100 मधून transparent score देतो.
5. प्रत्येक founder साठी email एकतर त्यांच्या website वरचा `public` email असतो किंवा domain वरून 5 patterns बनवून live **DNS MX** check केलेला `pattern_guess` असतो.
6. Student drafts generate करतो: LLM ला फक्त **allowed facts ची JSON list** दिली जाते; `fact_validator.py` hallucination, >120 words, किंवा AI-flattery reject करतो.
7. जर LLM fail झाला (किंवा API key नसेल), तर deterministic template fallback clean email तयार करतो.
8. कोणताही email **Approve** केल्याशिवाय पाठवता येत नाही.
9. पाठवताना backend मधला **`DEMO_MODE=true`** guard प्रत्येक email आणि Gmail link फक्त तुझ्या `TEST_EMAIL` वर redirect करतो — खऱ्या founder ला कधीच mail जात नाही.
10. शेवटी **9-stage Kanban Tracker** आणि **Audit Trail** मध्ये सगळे edits, sends, आणि manual `Mark Replied` stats save होतात.

```text
+-------------------------------------------------------------------+
|  FRONTEND (React + Vite + TypeScript + Tailwind + TanStack Query) |
|  Screens: Landing -> PasswordGate -> Profile -> People -> Drafts  |
|           -> Tracker -> Settings                                  |
+-------------------------------+-----------------------------------+
                                | HTTP JSON (/api/* + X-App-Token)
                                v
+-------------------------------------------------------------------+
|  BACKEND (FastAPI, Python 3.11 Async)                             |
|  Thin Routers (/api/*) ---> Services (Pure Business Logic)        |
|    - resume_parser.py    - matching.py (100-pt, no LLM)           |
|    - email_finder.py     - draft_generator.py + fact_validator.py |
|    - demo_mode.py + mailer.py    - analytics.py                   |
+--------+-----------------------------+-----------------------+----+
         |                             |                       |
         v                             v                       v
+-----------------+        +-----------------------+   +------------------+
| MONGODB         |        | UNIFIED LLM INTERFACE |   | SAFE MAIL LAYER  |
| (Motor+Beanie)  |        | llm.generate()        |   | DEMO_MODE=true   |
| 8 collections   |        | 1. Groq (free API)    |   | -> TEST_EMAIL    |
| 17 indexes      |        | 2. Ollama (local)     |   | aiosmtplib OR    |
|                 |        | 3. Template fallback  |   | Gmail link       |
+-----------------+        +-----------------------+   +------------------+
```

---

## 2. Glossary (20 Terms — प्रत्येकाचा 1-Line सोपा अर्थ)

- **API**: Frontend आणि backend एकमेकांशी बोलण्यासाठीचे URL endpoints (जसे `GET /api/people`, `POST /api/drafts/generate`).
- **Router**: FastAPI मधली thin file जी HTTP request घेते, auth check करते, आणि खऱ्या कामासाठी `service` ला call करते (उदा. `backend/app/routers/people.py`).
- **Service**: खरा business logic असलेली Python file — उदा. 100-point scoring (`matching.py`) किंवा fact checking (`fact_validator.py`).
- **Model**: MongoDB मधल्या एका collection चा Python class (उदा. `StartupDocument` -> `startups` collection).
- **Schema**: API request/response किंवा LLM output चा strict Pydantic blueprint — चुकीचा datatype आला तर लगेच error देतो.
- **Beanie**: MongoDB साठी async ODM (Object Document Mapper) — याच्या मदतीने आपण Python objects थेट MongoDB मध्ये save/query करतो.
- **Pydantic**: Python data validation library — प्रत्येक API body आणि प्रत्येक LLM JSON output याची shape check करते.
- **Motor**: MongoDB साठी async Python driver (Beanie आतमध्ये Motor वापरतो, जेणेकरून FastAPI block होत नाही).
- **CORS**: Browser ची security rule जी ठरवते की कोणत्या frontend URL (`localhost:5173`) ला backend (`localhost:8000`) call करण्याची permission आहे.
- **JWT / HMAC token**: Password बरोबर असेल तर backend देणारा signed token (`fn_<sha256>`), जो frontend प्रत्येक protected API request मध्ये `X-App-Token` header म्हणून पाठवतो.
- **robots.txt**: Website च्या root वरची public rule file (`https://site.com/robots.txt`) जी सांगते की कोणते pages scripts ने वाचू शकतात आणि कोणते नाही.
- **MX record**: DNS record जो सांगतो की त्या domain (`clueso.io`) वर emails accept करणारा mail server (जसे Google Workspace) अस्तित्वात आहे का.
- **SMTP**: Email पाठवण्याचा standard internet protocol (Local testing साठी port `1025`, internet mail delivery साठी port `25`/`587`).
- **RCPT TO**: SMTP मधली command जिथे server ला विचारतो "हा email address तुझ्याकडे आहे का?" — `DATA` न पाठवता, म्हणजे खरा mail जात नाही.
- **Catch-all**: असा mail server जो कोणताही random email address (`xyz123@domain`) ला पण `250 OK` म्हणतो, त्यामुळे खरा mailbox verify होत नाही.
- **Mailpit**: Local fake email inbox (`:1025` SMTP + `:8025` web UI) जो test emails पकडतो पण internet वर पाठवत नाही.
- **DEMO_MODE**: Backend मधला hard safety switch (`DEMO_MODE=true`) जो प्रत्येक email आणि Gmail link फक्त `TEST_EMAIL` कडे वळवतो.
- **Docker**: App + dependencies एका portable container मध्ये pack करणारे tool (ह्या submission साठी optional; app local Python+Node ने थेट चालतो).
- **Vite**: Fast frontend build tool आणि local dev server (`localhost:5173`) जो React+TypeScript code browser साठी bundle करतो.
- **TanStack Query**: React ची data-fetching library जी API caching, loading/error states, आणि mutation नंतर auto-refresh सांभाळते.

---

## 3. Screen-by-Screen Walkthrough (प्रत्येक Screen मागे काय घडते?)

### 1) Landing (`/`)
- **What I see**: FirstNote intro, 3-step explanation, grounded preview card, live startup count (`83`), Demo Safe badge, "Try the demo" button.
- **Frontend file**: `frontend/src/features/landing/LandingPage.tsx` (uses `useHealth.ts`).
- **API route**: `GET /api/health` (public, no login needed).
- **Router function**: `health_check()` in `backend/app/routers/health.py`.
- **Service**: `ping_mongo()` (`db/mongo.py`) + `list_collection_indexes()` (`db/indexes.py`).
- **Collections**: Reads counts from `startups`, `people`, and index metadata across all 8 collections.
- **What comes back**: `HealthResponse` JSON (`status`, `mongoConnected`, `demoMode`, `llmProvider`, `startupCount: 83`, `founderCount: 83`, `indexes`).

### 2) Login Gate (`PasswordGate`, blocks `/profile`, `/people`, `/drafts`, `/tracker`, `/settings`)
- **What I see**: "Unlock FirstNote Workspace" password box (default local password: `firstnote-demo`).
- **Frontend file**: `frontend/src/components/layout/PasswordGate.tsx` wrapping `AppShell.tsx`.
- **API route**: `POST /api/auth/login` (public) and `GET /api/auth/session` (protected).
- **Router function**: `login()` and `get_session()` in `backend/app/routers/auth.py`.
- **Service**: `verify_password()` + `create_access_token()` + `verify_access_token()` in `backend/app/core/security.py`.
- **Collections**: Reads/ensures single demo user in `users`; `get_session` reads `profiles`, `drafts`, `startups`, `people`.
- **What comes back**: `LoginResponse` with HMAC `token`, saved in `localStorage` and sent as `X-App-Token` header on every workspace API call.

### 3) Profile (`/profile` — Upload CV, Questionnaire, Edit Facts, Confirm, Delete)
- **What I see**: Drag-and-drop PDF/DOCX uploader (+ 1-click `/samples/` loader), short questionnaire, आणि खाली दोन वेगळे cards: **"From your CV"** व **"From your answers"** — प्रत्येक fact वर inline Edit, Remove/Restore, Add, आणि वरती **Confirm facts & unlock matching** + **Delete CV & Profile** buttons.
- **Frontend file**: `frontend/src/features/onboarding/ProfilePage.tsx` + `FactCategoryGroup.tsx` (`useProfile.ts`).
- **API routes**: `GET /api/profile`, `POST /api/profile/resume`, `POST /api/profile/samples/{name}`, `POST /api/profile/answers`, `POST /api/profile/facts`, `PATCH /api/profile/facts/{id}`, `POST /api/profile/confirm`, `DELETE /api/profile`.
- **Router functions**: `upload_resume()`, `save_questionnaire_answers()`, `add_custom_fact()`, `update_fact()`, `confirm_profile()`, `delete_profile()` in `backend/app/routers/profile.py`.
- **Service**: `parse_resume_document()` + `extract_text_from_bytes()` + `extract_resume_heuristic()` in `backend/app/services/resume_parser.py` (calls `llm.generate_with_meta()`).
- **Collections**: Reads/writes/deletes `profiles` (and reads `users`).
- **What comes back**: `ProfileResponse` with separated `fromResume`, `fromAnswers`, `extractionMethod` (`llm` or `heuristic`), `confirmed` flag, and `activeFactCount`.

### 4) People (`/people` — Ranked Table, Filters, Founder Drawer)
- **What I see**: Desktop वर 3 columns: डावीकडे **Filters** (`Sendable only`, Sector, City, Stage, Min Score, Email Status, Connection Type), मध्ये **Ranked Table** (`#`, Name/Role/Email badge, Startup/City, Top Connection + `+N`, Score Ring, Reason + bulk checkboxes), उजवीकडे **Founder Drawer** (6-part score bars, bio, `source_url`, email candidates, Notes+Reminder, Add to Tracker, Do Not Contact).
- **Frontend file**: `frontend/src/features/people/PeoplePage.tsx`, `PeopleFilters.tsx`, `FounderDrawer.tsx` (`usePeople.ts`).
- **API routes**: `GET /api/people`, `GET /api/people/{id}`, `POST /api/people/{id}/do-not-contact`, `POST /api/people/{id}/tracker`, `POST /api/people/{id}/notes`, `DELETE /api/people/notes/{note_id}`.
- **Router functions**: `list_ranked_people()`, `get_person_detail()`, `set_do_not_contact()`, `add_person_to_tracker()`, `create_person_note()` in `backend/app/routers/people.py`.
- **Service**: `score_founder_match()` and `select_best_email()` in `backend/app/services/matching.py`.
- **Collections**: Reads `profiles`, `startups`, `people`, `emailCandidates`, `notes`, `drafts`; writes `people`, `notes`, `events`.
- **What comes back**: `PeopleListResponse` (sorted `RankedPersonRow[]`) and `PersonDetailResponse`.

### 5) Drafts (`/drafts` — Generate, Edit, Regenerate, Approve, Send)
- **What I see**: वरती पिवळा **DEMO_MODE** banner + daily send cap (`X / 20`). 3 panes: डावीकडे Draft queue, मध्ये Editor (template, tone, `Regen`, Subject, Body + `X/120` word counter, Attach CV checkbox, **Approve Draft**, **Test Send SMTP**, **Open in Gmail (Demo Safe)**, **Mark as Sent**), उजवीकडे **Grounded Preview** (facts highlighted!) + **Facts Used** cards + Revision History.
- **Frontend file**: `frontend/src/features/drafts/DraftsPage.tsx`, `FactHighlightPreview.tsx` (`useDrafts.ts`).
- **API routes**: `GET /api/drafts`, `POST /api/drafts/generate`, `PATCH /api/drafts/{id}`, `POST /api/drafts/{id}/regenerate`, `POST /api/drafts/{id}/approve`, `POST /api/drafts/{id}/send`, `POST /api/drafts/{id}/mark-sent`.
- **Router functions**: `generate_drafts()`, `edit_draft()`, `regenerate_draft()`, `approve_draft()`, `send_draft_endpoint()`, `mark_draft_sent_manually()` in `backend/app/routers/drafts.py`.
- **Services**: `draft_generator.py` (`build_allowed_facts`, `generate_validated_draft`), `fact_validator.py` (`validate_draft_output`), `mailer.py` (`send_approved_draft`), `core/demo_mode.py` (`enforce_demo_recipient`).
- **Collections**: Reads `profiles`, `startups`, `people`, `emailCandidates`, `drafts`; writes `drafts`, `people` (`trackerStage`), `events`.
- **What comes back**: `DraftDetailResponse` or `SendDraftResponse` (with `actualRecipient`, `gmailComposeUrl`, `mailtoUrl`, and `deliveryMethod`).

### 6) Tracker (`/tracker` — 9-Stage Kanban, Mark Replied, Audit Trail, Analytics)
- **What I see**: वरती 4 Analytics cards (Sent, Replied & Calls, Reply Rate `%` + Best Hook, Follow-Up Reminders), खाली 9 Kanban columns (`New` -> `Archived`), प्रत्येक `Sent` card वर **Mark Replied** button, stage dropdown, आणि History icon क्लिक केल्यावर उजवीकडे **Audit Trail + Notes** panel.
- **Frontend file**: `frontend/src/features/tracker/TrackerPage.tsx`, `AuditTrailPanel.tsx` (`useTracker.ts`).
- **API routes**: `GET /api/tracker`, `PATCH /api/tracker/{person_id}/stage`, `GET /api/tracker/{person_id}/events`, `GET /api/analytics`.
- **Router functions**: `get_tracker()`, `update_tracker_stage()`, `get_person_audit_trail()` (`routers/tracker.py`) and `get_analytics_summary()` (`routers/analytics.py`).
- **Service**: `compute_analytics_summary()` and `normalize_stage()` in `backend/app/services/analytics.py`.
- **Collections**: Reads `people`, `startups`, `drafts`, `notes`, `events`; writes `people`, `drafts`, `notes`, `events`.
- **What comes back**: `TrackerListResponse`, `AuditEventItem[]`, and `AnalyticsSummaryResponse`.

### 7) Settings (`/settings` — Health, Password Check, Indexes)
- **What I see**: MongoDB status, DEMO_MODE target, active LLM provider/model, shared password verify form, आणि सर्व **8 collections व 17 custom indexes** ची table.
- **Frontend file**: `frontend/src/features/settings/SettingsPage.tsx`.
- **API routes**: `GET /api/health` and `POST /api/auth/login`.
- **Collections**: Reads index metadata via `list_collection_indexes()` and counts from `startups`, `people`.

---

## 4. Five Deep Dives (Worked Examples with Real Data)

### Deep Dive 1: How `data/startups.csv` Was Built
1. **Two polite collectors** — `backend/scripts/collect_startups.py` (YC canonical profiles) आणि `collect_nonyc_startups.py` (Stellaris VP portfolio). LinkedIn, Crunchbase, PitchBook, Tracxn कधीच touch केले नाहीत.
2. **`robots.txt` check before every request**: `RobotsCache` (`urllib.robotparser`) ने आधी `ycombinator.com/robots.txt` तपासले -> तिथे `/companies?*` disallowed होते, पण `/companies/<slug>` allowed होते (`Allow: /`). म्हणून MIT-licensed `yc-oss` index मधून फक्त slugs घेतले आणि allowed `/companies/<slug>` pages वाचले.
3. **Live site & cleanup drops**: `83` YC candidates scan करताना `10` dead websites, `7` oversized/non-India startups, आणि `1` app-store redirect (`play.google.com`) drop केले -> `65` YC startups मिळाले. नंतर Stellaris VP मधून `18` non-YC Indian startups जोडले (सर्व YC domains exclude करून) -> एकूण **83 unique startups** (`65` YC + `18` Stellaris VP; Bengaluru `65`, Delhi `7`, Mumbai `4`, Gurugram `3`, Hyderabad `3`, Chennai `1`).
4. **Manual HTML cleanup**: आधीच्या run मध्ये `1-hello@bolna.ai`, `u003erefunds@getswipe.in`, `customer.support@peekonow.com`, `service@gokiwi.in`, आणि multi-line Stellaris founder names आढळले — ते code fix करून साफ केले.
5. **Import validation (`backend/scripts/import_startups.py`)**: 18 columns check करतो (`name, website, domain, sector, city, stage, team_size, description, why_i_would_join, hiring_signal, founder_name, founder_role, founder_education, founder_past_companies, source_url, public_email, email_type, collected_at`). Duplicate domain, LinkedIn URL, shared platform host (`play.google.com`), किंवा चुकीचा `email_type` आला तर row reject करतो. Clean `startups.csv`: **83 read, 83 accepted, 0 rejected**.
6. **Real row example**: `RamAIn` (`ramain.ai`, Bengaluru, Pre-Seed, team `7`, Founder `Vansh Ramani`, edu `IIT Delhi;Carnegie Mellon University`, past `Meta`, `founders@ramain.ai` -> `generic_inbox`, source `https://www.ycombinator.com/companies/ramain`).

### Deep Dive 2: How the Email Finder Works & What Each Status Means
1. **Step 1 — Public page email first (`backend/scripts/find_emails.py`)**: कंपनीच्या स्वतःच्या website वर email असेल तर तो `method="public_page"` राहतो. Live DNS MX check (`dnspython`) करून MX असेल तर `status="public"` (नाहीतर `invalid`).
   - आमच्या 83 startups पैकी **42** कडे `public` email आहे:
     - `founder_personal` (**4**): थेट listed founder च्या नावाचा email (उदा. `sahil@retape.ai` — Sahil Singla).
     - `team_personal` (**4**): कंपनीतल्या दुसऱ्या person/teammate चा personal email (उदा. `dhruv.sahai@carpl.ai` — CARPL चे listed founder Vidur Mahajan आहेत).
     - `generic_inbox` (**34**): Team/role inbox (`founders@ramain.ai`, `hello@bolna.ai`, `careers@fluxauto.ai`).
2. **Step 2 — Pattern guesses (`method="pattern_guess"`)**: उरलेल्या **41** startups साठी `email_finder.py` 5 patterns बनवतो: `first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@` (एकच नाव असेल तर फक्त `first@`, उदा. `deepanshu@ethosx.finance`).
3. **Step 3 — Syntax + DNS MX check (`dnspython`)**: Domain वर valid mail server आहे का check करतो (Google Workspace `77`, M365 `3`, AWS SES `1`, Custom `1`, No MX `1`).
   - MX आहे -> **`guessed_mx_ok`** (**37** founders). **लक्षात ठेव**: हे फक्त **GUESS** आहेत! आपण फक्त domain ला mail server आहे हे तपासले आहे, तो mailbox खरोखर आहे का हे नाही — म्हणून UI कधीच याला "verified" म्हणत नाही.
   - MX नाही -> **`invalid`** (**1** founder).
4. **Step 4 — Optional local Port-25 `RCPT TO` (`backend/scripts/smtp_check.py`)**: आधी random address (`fn-catchall-...@domain`) पाठवून server **`catch_all`** आहे का पाहतो (`250` दिले तर `catch_all`). नसल्यास candidate वर `RCPT TO` करून `DATA` न पाठवता `QUIT` करतो: `250` -> **`smtp_verified`**, `550` -> **`invalid`**, port 25 blocked असेल तर **`unknown`**.
   - Local 3-domain sample run मध्ये: **`3` `smtp_verified`** आणि `12` invalid patterns reject झाले. उरलेल्या 37 pattern domains वर SMTP run केलेले नाही (`NOT MEASURED`).
   - एकूण run वेळ: **`12.90 s`** (`0.155 s/founder`), **`82 / 83` (`98.8%`)** usable (`42 public + 3 smtp_verified + 37 guessed_mx_ok`).

### Deep Dive 3: 100-Point Deterministic Matching (Worked Example)
`backend/app/services/matching.py` मध्ये **ZERO LLM** वापरला आहे — फक्त `profile.confirmed == True` आणि `removed == False` असलेले facts मोजतो.

**Worked Example**: Fictional student **Aarav Deshmukh** (B.Tech CS **IIT Delhi**, Intern at **Swiggy**, Skills: Python/FastAPI/React/TypeScript/LLM/MongoDB/Docker, Target Sectors: `AI`, `B2B SaaS`, Cities: `Bengaluru`, Stage: `Pre-Seed`) vs **Vansh Ramani (Founder/CTO at RamAIn, Bengaluru, Pre-Seed, team 7, `founders@ramain.ai`, Edu: IIT Delhi, Past: Meta, active careers link)**:
1. **Shared College / Employer (max 20)**: Student `IIT Delhi` == Founder `IIT Delhi` -> **`20 / 20`**.
2. **Sector Interest Overlap (max 25)**: Student (`AI`, `B2B SaaS`) overlaps Startup (`AI`, `B2B SaaS`) — 2 matches -> **`25 / 25`**.
3. **Skill & Tech Overlap (max 25)**: 3 capability families match (`Python/FastAPI`, `React/TypeScript`, `LLM/Applied AI` = `21` pts) + active hiring signal bonus (`+3`) -> **`24 / 25`**.
4. **City / Remote Fit (max 10)**: Student preferred `Bengaluru` == Startup `Bengaluru` -> **`10 / 10`**.
5. **Stage & Team Size Fit (max 10)**: `Pre-Seed` match (`+7`) + compact team `7 <= 35` (`+3`) -> **`10 / 10`**.
6. **Data Quality & Freshness (max 10)**: Verified `sourceUrl` (`+3`) + founder bio (`+2`) + team/hiring (`+2`) + `public` email (`+3`), collected recently (`0` stale penalty; >180d ला `-3`, >365d ला `-6`) -> **`10 / 10`**.
- **Total Score = `20 + 25 + 24 + 10 + 10 + 10 = 99 / 100`** (`sendable = True`, कारण `doNotContact = False` आणि `public` email आहे).

### Deep Dive 4: How a Draft Is Generated & Validated
1. **Closed-world input (`build_allowed_facts` in `draft_generator.py`)**: LLM ला raw CV कधीच पाठवत नाही — फक्त approved facts ची JSON list (`id`, `owner`, `category`, `text`, `source`) देतो (उदा. `res_edu_1`, `res_proj_1`, `fnd_name`, `stp_desc`).
2. **Strict schema (`DraftLLMOutput`)**: `llm.generate()` फक्त `{subject, body, usedFactIds, sharedConnectionFactId, cta}` JSON परत घेतो.
3. **Auto-CTA fix (`ensure_cta_in_body`)**: जर LLM ने `15-20 min chat` ask फक्त `cta` मध्ये ठेवला आणि `body` मध्ये विसरला, तर code तो आपोआप sign-off आधी `body` मध्ये append करतो.
4. **7-rule validator (`validate_draft_output` in `fact_validator.py`)**:
   - प्रत्येक `usedFactId` allowed list मध्ये हवा (आणि किमान 1 student + 1 startup/founder fact).
   - `25 <= words <= 120`.
   - Founder चे first name + startup नाव + startup चा एक specific topic हवा.
   - कोणतेही invented college/company (उदा. `Stanford` facts मध्ये नसेल तर reject) किंवा invented number (`99000` reject; फक्त `15`/`20` chat min आणि `2023-27` सारख्या grounded short year ranges allowed).
   - जास्तीत जास्त 1 shared college/company hook.
   - `15-20 min` low-friction chat ask हवा.
   - Zero AI branding (`"As an AI"`, `"FirstNote"`), zero flattery (`"visionary"`, `"game-changing"`), zero `"hope this email finds you well"`.
5. **Retry + Fallback**: 1st try fail झाला तर exact error messages देऊन LLM ला **1 retry** करतो. तरीही fail (किंवा API key नसेल) तर `build_deterministic_template_draft()` स्वच्छ 5×4 template बनवतो.

### Deep Dive 5: How `DEMO_MODE` Guarantees Zero Real Founder Emails
- **Exact code**: `backend/app/core/demo_mode.py` -> `enforce_demo_recipient()` आणि `build_safe_compose_links()`.
- **How it works**:
  1. `DEMO_MODE` default `True` असतो (backend config मध्ये; request body मध्ये `demoMode=false` पाठवण्याचा field च नाही!).
  2. `mailer.py` मध्ये `send_approved_draft()` SMTP connect करण्यापूर्वी `enforce_demo_recipient()` ला call करतो. `cfg.demo_mode` True असल्यास `actual_to` नेहमी `cfg.test_email` ला overwrite होतो. जर `TEST_EMAIL` रिकामा किंवा invalid असेल, तर `DemoModeSafetyError` raise होऊन mail **अडवला जातो** (कधीच real founder कडे fallback होत नाही).
  3. Gmail / `mailto:` links सुद्धा `build_safe_compose_links()` मधून जातात, त्यामुळे `to=` नेहमी `TEST_EMAIL` च असतो.
  4. **Proof**: `backend/tests/test_demo_guard.py` (3 tests) + local SMTP sink test ने wire `RCPT TO` फक्त `TEST_EMAIL` ला गेले आणि `info@coulomb.ai` ला गेले नाही हे सिद्ध केले.

---

## 5. Honest Weak Spots (जे अजून कमजोर किंवा मर्यादित आहे — खरं सांगायचं!)

1. **अनेक founders चा college / past company नाही**: फक्त **`28/83` (`33.7%`)** founders कडे college आणि **`20/83` (`24.1%`)** कडे past company आहे (कारण Stellaris VP आणि काही YC pages वर bio नसतो; आपण LinkedIn scrape केले नाही आणि guess ही केले नाही). त्यामुळे 100 मधून 20 marks चा shared-pedigree bucket बर्‍याच जणांसाठी `0/20` राहतो.
2. **"Usable" म्हणजे "100% deliverable" नाही**: `email_report.md` मधले `82/83 (98.8%) usable` मध्ये **37** जण `guessed_mx_ok` आहेत (फक्त domain ला MX आहे, mailbox नक्की अस्तित्वात आहे याची खात्री नाही) आणि **34** जण `generic_inbox` (`hello@`, `founders@`) आहेत. खऱ्या founder चा थेट verified/personal address फक्त `4 founder_personal + 3 smtp_verified = 7/83` आहे!
3. **LLM draft validator 100% pass होत नाही**: Real CV वर 3 drafts मध्ये `2/3` live Groq LLM ने pass केले आणि `1/3` ला deterministic template fallback लागला. Fallback थोडा formal/template-like वाटतो.
4. **SMTP check पूर्ण 40 domains वर केलेला नाही**: `smtp_check.py` फक्त 3 domains वर sample run केले (`3 smtp_verified`, `12 invalid`), बाकी 37 domains वर `NOT MEASURED` आहे.
5. **Manual reply tracking & single-user auth**: Auto IMAP/Gmail reply detection नाही (`Mark Replied` manual आहे). Auth साठी एकच shared `APP_PASSWORD` आहे (multi-user signup नाही).
6. **Dataset static CSV आहे**: `startups.csv` आपोआप दररोज update होत नाही; नवीन data साठी scripts पुन्हा run कराव्या लागतात.

---

## 6. Viva Prep — 20 Likely Questions & Short, Honest Answers

1. **Why MongoDB instead of PostgreSQL?**
   MongoDB मध्ये nested documents (`fromResume`, `fromAnswers`, `history[]`, `checks{}`) schema migrations शिवाय नैसर्गिकरीत्या बसतात, आणि FARM stack (FastAPI + React + MongoDB) assignment spec मध्ये fixed होता. तरीही 8 collections वर 17 proper indexes (unique `domain`, unique `(startupId, name)`) लावले आहेत.
2. **Why deterministic 100-point matching instead of LLM / vector embeddings?**
   Deterministic Python scoring वेगवान (`<5ms`), `$0` cost, 100% reproducible, आणि प्रत्येक mark चा exact reason (`+25 Sector`, `+20 IIT Delhi`) दाखवतो. Vector embeddings मध्ये "हा founder #1 का आला?" याचे exact स्पष्टीकरण देता येत नाही.
3. **Why not scrape LinkedIn?**
   LinkedIn च्या Terms of Service आणि `robots.txt` scraping ला मनाई करतात, आणि assignment मध्ये hard rule होता. आम्ही फक्त public `robots.txt`-allowed pages वापरले आणि `import_startups.py` मध्ये `linkedin.com` URLs थेट reject केले.
4. **How did you obey `robots.txt`?**
   `urllib.robotparser.RobotFileParser` प्रत्येक domain वर आधी `robots.txt` तपासतो. यातून आम्हाला कळले की `ycombinator.com/robots.txt` `/companies?*` block करतो पण `/companies/<slug>` allow करतो — म्हणून आम्ही `/companies?*` कधीच hit केले नाही.
5. **What does "usable" mean in your email report — are 98.8% deliverable?**
   नाही! मी स्पष्ट वेगळे सांगतो: `82/83` पैकी `42` company sites वरचे `public` आहेत (`4` founder personal, `4` team personal, `34` generic inbox), `3` Port-25 `smtp_verified` आहेत, आणि `37` फक्त `guessed_mx_ok` (pattern guess + live MX). `guessed_mx_ok` ला आम्ही कधीच "verified" म्हणत नाही.
6. **What is a catch-all mail server and how do you handle it?**
   Catch-all server कोणत्याही चुकीच्या address ला पण `250 OK` म्हणतो. `smtp_check.py` आधी random `fn-catchall-...@domain` तपासतो; त्याने `250` दिले तर domain `catch_all` mark करतो आणि कधीच `smtp_verified` म्हणत नाही.
7. **Why didn't you send emails in `smtp_check.py`?**
   `smtp_check.py` फक्त `EHLO -> MAIL FROM:<> -> RCPT TO -> QUIT` करतो — `DATA` command कधीच देत नाही, त्यामुळे कोणताही email body जात नाही.
8. **How do you guarantee a bug in the UI won't email a real founder?**
   `DEMO_MODE=true` **backend** मध्ये `demo_mode.py` मध्ये enforce केला आहे (`enforce_demo_recipient`). Request body मध्ये override flag नाही, `TEST_EMAIL` missing असेल तर send crash/refuse होतो, आणि Gmail/`mailto:` links सुद्धा `TEST_EMAIL` लाच redirect होतात.
9. **What happens if the user has ZERO API keys?**
   `LLM_PROVIDER=auto` key नसेल तर आपोआप `template_fallback` निवडतो: CV साठी regex/section parser (`extract_resume_heuristic`) आणि warning banner, matching साठी Python (no LLM), आणि drafts साठी 5×4 validated deterministic templates.
10. **How do you prevent the LLM from hallucinating resume facts?**
    दोन layers: (1) Draft generator ला फक्त approved `AllowedFact` JSON IDs देतो (raw CV नाही), (2) `fact_validator.py` unknown IDs, invented colleges/companies/numbers, >120 words, आणि flattery reject करतो — 1 retry नंतर fallback वापरतो.
11. **Why separate "From your CV" and "From your answers" with a Confirm gate?**
    AI ने CV मधून चुकून काही काढले किंवा जुनी skill काढली तर student ला ते edit/remove करता आले पाहिजे. `profile.confirmed == True` होईपर्यंत `matching.py` score `0` देतो.
12. **How did you handle Groq API model deprecation or 429 rate limits?**
    Live `/models` check करून active `openai/gpt-oss-120b` वापरले; `openai_compat.py` मध्ये HTTP 429 साठी 2 exponential retries (`1.0s`, `2.5s`) आणि नंतर `template_fallback` आहे.
13. **Why is there no Gmail OAuth or automatic reply detection?**
    2-day free-tier build मध्ये OAuth app verification आणि IMAP credentials ठेवणे मोठा overhead/risk आहे. म्हणून manual `Mark Replied` ठेवला आणि `KNOWN_LIMITATIONS.md` मध्ये `Message-ID` / `In-Reply-To` IMAP polling design लिहिले आहे.
14. **Why is there a "Open in Gmail + Mark as Sent" path alongside `aiosmtplib`?**
    Render/Vercel सारखे free cloud hosts outbound SMTP ports (`25`/`465`/`587`) block करतात. Local मध्ये Mailpit + `aiosmtplib` चालतो, आणि cloud मध्ये Gmail prefilled link (`TEST_EMAIL` ला redirected) चालतो.
15. **How does authentication work without OAuth?**
    Env मधील shared `APP_PASSWORD` constant-time `secrets.compare_digest` ने check होतो, HMAC-SHA256 token issue होतो, आणि `Depends(verify_access_token)` सर्व workspace `/api/*` routers वर (फक्त `/api/health` आणि `/api/auth/login` सोडून) लागतो.
16. **What would you do if you had a budget for paid APIs?**
    (1) Paid verification (ZeroBounce / MillionVerifier / Hunter API) वापरून `37` `guessed_mx_ok` मधून खरे deliverable mailboxes वेगळे करेन; (2) Licensed company/funding APIs (Harmonic / Crunchbase API) वापरून missing founder bios व team sizes भरेन; (3) Dedicated transactional SMTP (Postmark/SES) + inbound webhook reply tracking जोडेन.
17. **What would break first at 100,000 users?**
    (1) `GET /api/people` सध्या सर्व startups/founders memory मध्ये load करून score करतो — 100k users × 10k startups ला precomputed scores, pagination, आणि MongoDB aggregation / Redis cache लागेल; (2) Single shared `APP_PASSWORD` जाऊन per-user JWT/OAuth आणि tenant isolation (`userId` on every query) लागेल; (3) Synchronous bulk draft generation साठी background task queue (Celery/ARQ/BullMQ) लागेल; (4) MongoDB Atlas M0 (512 MB) आणि Groq free RPM लगेच संपेल.
18. **Why keep routers thin and business logic in `services/`?**
    Business logic (`matching.py`, `fact_validator.py`, `analytics.py`, `demo_mode.py`) HTTP framework पासून वेगळे असल्यामुळे fast unit tests (`pytest` ~2s) database किंवा server न चालवता लिहिता येतात आणि code वाचायला सोपा राहतो.
19. **How do you make sure API keys or student CVs never leak into Git?**
    `.gitignore` मध्ये `.env`, `samples/`, `uploads/`, `*.pdf`, `*.docx` पहिल्या commit आधीच टाकले, आणि `backend/scripts/secret_scan.py` प्रत्येक push आधी `git ls-files` मध्ये keys (`gsk_`, `sk-`, `AIza`, `mongodb+srv://`) व forbidden files scan करतो.
20. **What was the trickiest real bug you caught during testing?**
    तीन real bugs पकडले: (a) YC मधला एक startup (`RecordBook`) `play.google.com` वर redirect होत होता आणि HTML मधून `u003erefunds@` सारखे escaped emails येत होते — ते clean केले; (b) Groq ने `2023-2027` ला `2023-27` लिहून `fact_validator` चा number check trigger केला आणि `cta` body बाहेर ठेवला — म्हणून short-year support व `ensure_cta_in_body()` जोडले; (c) सुरुवातीला workspace routers वर `verify_access_token` नव्हता — audit मध्ये पकडून सर्व 5 routers वर लावला.
