# Amazon Bedrock models shown on the page you named (read 2026-12-19)

Source: `https://aws.amazon.com/jp/bedrock/` (landing page, no model list) and the page it links to for models, `https://aws.amazon.com/jp/bedrock/model-choice/`. Descriptions below are my short Japanese-to-English paraphrases of the page's own text, not the vendors' specifications.
The page shows 9 featured cards out of "hundreds of models", so this is NOT the full catalogue. Which models you can call depends on your account, region and access approval; check in the Bedrock console before relying on any row.

| # | Provider | Model (as named on the page) | Page description (paraphrase) | Note on the page |
|---|---|---|---|---|
| 1 | OpenAI | Daybreak Blue: GPT-6 Luna | high-volume defensive tasks: summarising findings, extracting affected components, triage report classification | needs Daybreak access registration |
| 2 | OpenAI | Daybreak Red: GPT-6 Cyber | specialised for advanced security tasks: vulnerability research, exploit reproduction, mitigation development | needs Daybreak access registration |
| 3 | OpenAI | Daybreak Blue: GPT-6 Sol | for approved defence teams: reviewing code changes, verifying patches, multi-step incident investigation | needs Daybreak access registration |
| 4 | OpenAI | GPT-6.2 Astra | most advanced reasoning, coding, research and agent work; an Ultrafast mode for latency-sensitive apps | |
| 5 | OpenAI | GPT-6.2 Sol | advanced reasoning and tool use for frequent coding, document and data analysis, routine professional workflows | |
| 6 | Anthropic | Claude Fable 5.2 | frontier model for technical work: coding, finance, science | |
| 7 | OpenAI | GPT-6.1 Terra | fast, efficient model for visual reasoning, computer use, agentic coding at a fraction of frontier cost | |
| 8 | Anthropic | Claude Haiku 5.5 | fastest and most efficient model of the Claude 5.5 family | |
| 9 | OpenAI | GPT-6.1 Sol | tuned frontier model for agentic workflows, coding projects and knowledge work (shown after "show 1 more") | |

Providers the page names for on-demand access: AI21 Labs, Anthropic, Cohere, DeepSeek, Luma AI, Meta, Mistral AI, OpenAI, Qwen, Stability AI, TwelveLabs, Writer, Amazon. Featured provider blurbs: Amazon (multimodal FM family), Anthropic, DeepSeek (step-by-step reasoning), Mistral AI (agent reasoning, multimodal), Meta (image and language reasoning), OpenAI (agentic coding, data analysis).
The navigation also shows "Amazon Ergo", described as a fast, low-cost open-weight frontier model for software engineering and agent workflows; the page does not list it as a Bedrock model card, so it is not a row above.

## Rules for using any of these with the unit pack
- The pack is public toy data (`unitpack-1.json`); a model may be asked to describe or classify entries. Players keep their own AWS credentials; none is stored in the repo, the pack, or sent by us.
- No model output is trusted as a signature, a key, or a security decision; checks stay with `unitpack.verify` and σ2.
- Treat the security-oriented Daybreak rows as out of scope here: they need separate access approval and are for defence teams.
