# AI projects

## Secure RAG Assistant (github.com/venkiverse/secure-rag-assistant)

Python, FastAPI, Claude, Azure AI Search. A document Q&A assistant that answers employee questions from company documents, with every claim cited to the exact source passage using Claude's citations feature. Access control is enforced inside the retriever before ranking, so users never receive content from documents their group can't read. It supports a BM25 backend and an Azure AI Search backend with OData security filters and Entra ID auth. Guardrails drop retrieved chunks that contain prompt injection and mask PII (email, phone, card, PAN, Aadhaar) before text reaches the LLM. An audit log stores questions only as hashes. It has an offline retrieval evaluation (hit@4, MRR, access-leak checks) and 15 automated tests.

## AI Recovery Coach (github.com/venkiverse/ai-recovery-coach)

Python, FastAPI, Claude, Azure. A wearable health app: an API turns daily wearable data (HRV, resting heart rate, sleep, workouts) into recovery and strain scores, using a personal 30-day baseline and Banister TRIMP training load. Claude, with structured outputs, writes a daily training plan that explains its reasoning, with a rule-based fallback when the model is unavailable. It uses API-key auth, upload validation and hardening headers, and only derived scores are sent to the LLM, never raw health data. Azure infrastructure is written as code in Bicep: Container Apps, Key Vault with managed identity and RBAC, Log Analytics. 11 automated tests.

## AI Cloud Security Auditor (github.com/venkiverse/ai-cloud-security-auditor)

Python, boto3, Claude, AWS. A read-only AWS scanner (runs under the SecurityAudit policy) that checks S3, security groups, IAM, the root account, EBS encryption and CloudTrail for misconfigurations. Claude, with structured outputs, ranks findings by real exposure and generates step-by-step fixes with AWS CLI commands, flagging fixes that could disrupt workloads. AWS account IDs are redacted before any data reaches the LLM, and it falls back to a rule-based report if the AI step fails. A --fail-on severity gate supports CI/CD pipelines. 8 unit tests using fake AWS clients.

## AI Portfolio Assistant (github.com/venkiverse/ai-portfolio-assistant)

This assistant. Recruiters ask questions about Venkatesh and get answers grounded in his profile, with citations. Each question and answer can be logged to a Notion database.

## Agentic Market-Signal and Paper-Trading System

Claude, MCP, Python. A Claude-based agent that pulls live Nifty index and option-chain data through MCP tools and turns technical signals (Supertrend, RSI, Bollinger Bands) into entry and exit calls. It runs unattended as scheduled agents: a 9 AM pre-market outlook, intraday signal checks and automatic paper-trade logging. Every signal and trade is logged for accuracy review, so the strategy is measured on paper before any real capital.

## AI Video Production Pipeline

Claude Code, browser automation. An agent workflow that researches top-performing Shorts on YouTube and X, then writes original scripts and edits the creator's own footage into 1080×1920 videos. Automated quality gates (resolution, true 29.97 fps, audio on the first frame) run before every publish. Style and feedback rules are stored in persistent agent memory, so each new video follows the channel's format without re-briefing.
