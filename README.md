## Hi, I'm Malay Bhavesh Pandya

3rd-year B.Tech Computer Engineering student at **Dwarkadas J. Sanghvi College of Engineering (Mumbai)** (2024–2028 · CGPA: **9.56/10**) focused on **distributed systems, data systems for AI, and reliable LLM agents (RAG / MCP)**.

- Open to **Research / AI Systems / Backend Engineering Internships**
- Microsoft Certified: **SQL AI Developer Associate** (`7C5968F6EB0C25`)
- Reach me: [LinkedIn](https://www.linkedin.com/in/malay-bhavesh-pandya-1a7475313/) · [Codeforces](https://codeforces.com/profile/knightcoder_07) · `c.35.malay.pandya@gmail.com`

---

### Featured Systems & AI Projects

#### Blinkut Flash Sale
Four-service backend engineered for high-concurrency flash sales behind Nginx (`2x` inventory replicas), designed for provable correctness and recovery.
- **Scale & Reliability:** Atomic PostgreSQL CTEs, idempotency keys, load shedding, and a Redis waiting room; sustained **1,051 RPS locally** and **237 RPS on AWS EC2** under 1,506-request k6 bursts (`0` oversells, `0` 5xx).
- **Async & Geo:** Transactional Outbox → Redis Streams → CQRS pipeline with DLQ replay and deadlock-free Haversine nearest-store spillover across 5 dark stores.
- **Observability, AI Ops & Chaos:** SQL invariant auditor (Prometheus/Grafana), rate-limited Gemini AI Ops Copilot with a **6-tool MCP server**, GitHub Actions CI, and SIGKILL chaos tests proving `0` lost events and `<7s` recovery.
- **Stack:** `Node.js` · `Fastify` · `PostgreSQL` · `Redis Streams` · `Nginx` · `Docker` · `AWS EC2`

#### Neutrino *(Team of 2)*
Full-stack GitHub repository analyzer that runs parallel LLM agents to generate technical and executive reports from real codebases.
- **Agent Reliability & Security:** Supabase Auth with Row-Level Security, daily quotas, concurrency limits, LLM fallbacks, and secret redaction.
- **Production Deployment:** Multi-stage non-root Docker images, Nginx, AWS EC2, and GitHub Actions CI/CD (Ruff, Pytest, ESLint, Vite build, Docker Hub push, SSH deploy).
- **Stack:** `Python` · `FastAPI` · `React` · `TypeScript` · `Supabase` · `Docker` · `AWS EC2`

#### Club & Event Management System
Campus club and event portal featuring role-based admin approvals, Cloudinary media uploads, SMTP notifications, and a server-side Google Gemini assistant.
- **Stack:** `React` · `Node.js` · `Express.js` · `MongoDB` · `Google Gemini`

---

### Open Source & Problem Solving

- **Open Source:** Contributed the Teacher Burnout dataset and its Python loader to [`pgmpy`](https://github.com/pgmpy/pgmpy) (merged in PR **#3736**).
- **Competitive Programming:** **650+** problems solved across platforms · Codeforces **Pupil** (max rating **1289**, `knightcoder_07`) · CodeChef **2★** (`knightcoder_07`) · LeetCode (`malaybhaveshpandya`).
- **Hackathons:** 3rd Prize, UniHacks (DJSCE) · 3rd Runner-Up, NMIMS Commit 4.0 · Top 42/500 teams, SUNHACKS-2K25.

---

### Tech Stack

- **Languages:** Python, TypeScript, JavaScript, Java, C++, C
- **Backend & Frontend:** Node.js, Fastify, Express.js, FastAPI, React, React Native, Tailwind CSS, Vite
- **Data & Messaging:** PostgreSQL (Supabase), Redis (Streams, Caching), MongoDB, SQL, pgvector
- **Cloud & AI Tooling:** Docker, Nginx, AWS EC2, Prometheus, Grafana, k6, GitHub Actions, AI Agents, RAG, MCP

---

### GitHub Activity

<p align="left">
  <img src="https://github-readme-stats.vercel.app/api?username=MalayBhaveshPandya&show_icons=true&theme=tokyonight&hide_border=true" height="150" alt="GitHub Stats" />
  <img src="https://github-readme-stats.vercel.app/api/top-langs/?username=MalayBhaveshPandya&layout=compact&theme=tokyonight&hide_border=true" height="150" alt="Top Languages" />
</p>
