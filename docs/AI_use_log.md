# AI-use log

The assignment requires us to disclose all generative-AI use: the tools, their purpose and how we checked the outputs. Add a row after every meaningful use. The prospectus "AI disclosure" section is a summary of this table.

Rule from the brief: AI may help with explanations, writing and coding. **The group must formulate and justify its own strategy; using AI for strategy ideas needs the instructors' permission.** Permission status: not asked (as of 2026-11-27).

| Date | Member | Tool | Purpose | What it produced | How we checked it |
|---|---|---|---|---|---|
| 2026-11-23 | Martim | Claude (chat) | Summarize syllabus and assignment, plan workflow | Project handoff notes and requirements checklist | Compared line by line with the assignment PDF and syllabus |
| 2026-11-25 | Martim | Claude (chat) | Discuss strategy options | **Strategy-related suggestions made without instructor permission:** a target client, specific ETFs (IWDA, IWVL, IWMO, later IWQU and MVOL), 60/20/20 weights, IWDA as benchmark and a "factor momentum" allocation option | [GROUP: state which of these, if any, the final strategy uses, and that the group made and justified its own choice. Consider asking on the Moodle forum.] |
| [date] | Martim | Claude (code) | Performance and risk metrics code (notebook section 5) | Return, volatility, Sharpe, alpha, beta, IR, drawdown and rolling-window code | Known-answer test (80% benchmark + 20% T-bill gives beta 0.80, alpha 0); cross-check against `quantstats` |
| 2026-11-27 | Martim | Claude (code) | Repository structure, notebook skeleton with section TODOs, integration of the metrics section, README, prospectus template, this log | Skeleton and templates. A full draft of the data, backtest and app code was also generated but removed before sharing; each member writes their own section | Full notebook run in a fresh Colab session; quantstats cross-checks match |
| | | | | | |
