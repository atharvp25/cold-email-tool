# Architecture Overview — FirstNote

```mermaid
flowchart LR
    subgraph Client["Frontend (React + Vite + TS + TanStack Query)"]
        LP["Landing & Auth"]
        OB["CV Upload & Fact Review"]
        PP["Ranked Founders & Drawer"]
        DR["Draft Editor & Fact Highlights"]
        TR["Kanban Tracker & Analytics"]
    end

    subgraph API["Backend (FastAPI + Python 3.11)"]
        RT["Thin Routers (/api/*)"]
        RP["resume_parser.py"]
        MT["matching.py (Deterministic 100pt)"]
        EF["email_finder.py (Public + DNS MX)"]
        DG["draft_generator.py + fact_validator.py"]
        DM["demo_mode.py + mailer.py (Guard)"]
        LLM["llm.generate(prompt, schema)"]
    end

    subgraph Providers["Zero-Cost Providers & Fallbacks"]
        OA["OpenAI-Compatible (Groq Free Tier)"]
        OL["Ollama Local"]
        TF["Deterministic Template Fallback"]
    end

    subgraph Storage["Data & Local Mail"]
        MG[("MongoDB / Beanie (8 Collections)")]
        MP["Mailpit SMTP (:1025 / :8025)"]
        GM["Prefilled Gmail / Mailto Link (TEST_EMAIL)"]
    end

    Client <-->|"Typed JSON REST"| RT
    RT --> RP & MT & EF & DG & DM
    RP --> LLM
    DG --> LLM
    LLM --> OA & OL & TF
    RP & MT & EF & DG & DM <--> MG
    DM -->|"DEMO_MODE=true redirects all To: -> TEST_EMAIL"| MP
    DM -->|"Hosted fallback (Render blocks Port 25/587)"| GM
```

