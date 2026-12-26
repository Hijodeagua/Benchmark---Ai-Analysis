# Unmatched model names

Names below did not map to a canonical model. They are shown on the page as
separate provisional entries and are never merged automatically. To merge one,
add a row to `data/registry/mapping.csv` with status `reviewed`; to block a
suggestion, add it with status `rejected`. `reports/mapping_candidates.csv`
has the same rows in a form that can be edited and applied with
`python -m pipeline.apply_mapping`.

"Variant of" means the name equals a canonical model once effort or mode
words (High, Thinking, Max, Preview...) and dates are removed. It is a hint,
not a match.

| Source | Names seen | Matched | Unmatched | Unmatched with a variant hint |
|---|---:|---:|---:|---:|
| arena | 495 | 268 | 227 | 52 |
| epoch | 87 | 87 | 0 | 0 |
| openrouter | 137 | 105 | 32 | 0 |

## arena (227)

| Source name | Best tier on page | Variant of | Fuzzy suggestions (model_id, similarity) |
|---|---:|---|---|
| `Alpaca 13B` | 4 |  | none |
| `Amazon Nova 2 Lite` | 4 |  | `amazon-nova-lite` (0.97) |
| `Amazon Nova Lite 1.0` | 4 |  | `amazon-nova-lite` (0.94) |
| `Amazon Nova Micro 1.0` | 4 |  | `amazon-nova-micro` (0.94), `amazon-nova-pro` (0.81) |
| `Amazon Nova Pro 1.0` | 4 |  | `amazon-nova-pro` (0.93), `amazon-nova-micro` (0.81) |
| `amazon-nova-experimental-chat (10-09)` | 4 |  | none |
| `amazon-nova-experimental-chat (10-20)` | 4 |  | none |
| `amazon-nova-experimental-chat (11-10)` | 4 |  | none |
| `amazon-nova-experimental-chat (12-10)` | 4 |  | none |
| `amazon-nova-experimental-chat (26-01-10)` | 4 |  | none |
| `amazon-nova-experimental-chat (26-02-10)` | 4 |  | none |
| `Athene 70B (0725)` | 4 |  | none |
| `Athene V2 Chat` | 4 |  | none |
| `Aya Expanse 32B` | 4 |  | none |
| `Aya Expanse 8B` | 4 |  | none |
| `Beam 1.0 501B A23B` | 4 |  | none |
| `ChatGLM 6B` | 4 |  | `chatglm2-6b` (0.95) |
| `ChatGLM3 6B` | 4 |  | `chatglm2-6b` (0.9) |
| `ChatGPT-4o Latest (20250326)` | 4 |  | none |
| `Claude 3.7 Sonnet (Thinking 32K, 20250219)` | 4 | `claude-3-7-sonnet` | `claude-3-7-sonnet` (0.8) |
| `Claude Opus 4 (Thinking 16K, 20250514)` | 4 | `claude-opus-4` | `claude-opus-4` (0.78) |
| `Claude Opus 4.1 (Thinking 16K, 20250805)` | 4 | `claude-opus-4-1` | `claude-opus-4-1` (0.78) |
| `Claude Opus 4.5 (High, 32K, 20251101)` | 4 | `claude-opus-4-5` | `claude-opus-4-5` (0.85) |
| `Claude Sonnet 4 (Thinking 32K, 20250514)` | 4 | `claude-sonnet-4` | `claude-sonnet-4` (0.79), `claude-sonnet-4-6` (0.75), `claude-sonnet-4-5` (0.75) |
| `Claude Sonnet 4.5 (High, 32K, 20250929)` | 4 | `claude-sonnet-4-5` | `claude-sonnet-4-5` (0.86) |
| `Code Llama 34B Instruct` | 4 |  | `llama-3-1-8b` (0.82), `llama-3-2-3b` (0.81), `llama-3-2-1b` (0.81) |
| `Code Llama 70B Instruct` | 4 |  | `llama-3-3-70b` (0.84), `llama-3-1-70b` (0.84), `llama-3-70b` (0.83) |
| `Command A (03-2025)` | 4 | `command-a` | `cohere-command-a` (0.88), `command-a` (0.75) |
| `Command R (08-2024)` | 4 | `command-r` | `c4ai-command-r-08-2024` (0.88), `command-r` (0.78) |
| `Command R+ (08-2024)` | 4 | `command-r` | `c4ai-command-r-08-2024` (0.88), `command-r` (0.78) |
| `DBRX Instruct Preview` | 4 | `dbrx` | `dbrx` (0.77) |
| `DeepSeek-Coder-V2` | 4 |  | `deepseek-coder-v2-236b` (0.88), `deepseek-prover-v2-671b` (0.84), `deepseek-coder-6-7b` (0.84) |
| `DeepSeek-V3.1-Terminus (Thinking)` | 4 | `deepseek-v3-1-terminus` | `deepseek-v3-1` (0.83), `deepseek-v3-1-terminus` (0.83), `deepseek-v3-2` (0.78) |
| `DeepSeek-V4-Flash Preview (High)` | 4 |  | `deepseek-v4-flash` (0.84), `deepseek-v4-1-flash` (0.83), `deepseek-v4-flash-0731` (0.78) |
| `DeepSeek-V4-Pro (High, 20260813)` | 4 |  | `deepseek-v4-pro` (0.81), `deepseek-v4-pro-0813` (0.81) |
| `DeepSeek-V4-Pro Preview (High)` | 4 |  | `deepseek-v4-pro` (0.83), `deepseek-v4-pro-0813` (0.76) |
| `DeepSeek-V4.1-Flash-20261017 (Max)` | 4 |  | `deepseek-v4-1-flash-1017` (0.92), `deepseek-v4-1-flash` (0.83), `deepseek-v4-flash-0731` (0.82) |
| `DeepSeek-V4.1-Flash-20261214 (Max)` | 4 |  | `deepseek-v4-1-flash-1017` (0.84), `deepseek-v4-1-flash` (0.83), `deepseek-v4-flash-0731` (0.82) |
| `Devstral 2` | 4 |  | `devstral-small-2` (0.78), `codestral` (0.78) |
| `Devstral Medium (2507)` | 4 |  | `mistral-medium-3-1` (0.8), `mistral-medium-3` (0.8), `magistral-medium-1-2` (0.76) |
| `Dola Seed 2.0 Pro` | 4 |  | `doubao-seed-2-0-pro` (0.86), `doubao-seed-2-1-pro` (0.79) |
| `Dolphin 2.2.1 Mistral 7B` | 4 |  | `mistral-7b-v0-3` (0.75) |
| `ERNIE 5.0 (0110)` | 4 |  | none |
| `ERNIE 5.1` | 4 |  | none |
| `Ernie 5.5 Flash Preview` | 4 |  | `gemini-3-flash` (0.79) |
| `ERNIE-5.0-Preview (1022)` | 4 |  | none |
| `ERNIE-5.0-Preview (1203)` | 4 |  | none |
| `Falcon 180B Chat` | 4 | `falcon-180b` | `falcon-180b` (0.83) |
| `FastChat-T5 3B` | 4 |  | none |
| `Gemini 2.5 Flash-Lite Preview (Non-Thinking, 09-2025)` | 4 |  | `gemini-2-5-flash-lite-sep-2025` (0.85), `gemini-2-5-flash-lite-jun-2025` (0.83), `gemini-2-5-flash-sep-2025` (0.78) |
| `Gemini 2.5 Flash-Lite Preview (Thinking, 06-17)` | 4 |  | `gemini-2-5-flash-lite-jun-2025` (0.89), `gemini-2-5-flash-apr-2025` (0.79), `gemini-2-5-flash-lite-sep-2025` (0.76) |
| `Gemini 3 Flash (Minimal)` | 4 | `gemini-3-flash` | `gemini-3-6-flash` (0.97), `gemini-3-5-flash` (0.97), `gemini-3-5-flash-lite` (0.88) |
| `Gemini 3.1 Flash-Lite Preview` | 4 | `gemini-3-1-flash-lite` | `gemini-3-flash` (0.88), `gemini-2-0-flash-lite` (0.85), `gemini-3-1-flash-lite` (0.83) |
| `Gemini Advanced (0514)` | 4 |  | none |
| `Gemini Pro` | 4 |  | `gemini-3-pro` (0.95), `gemini-3-1-pro` (0.9), `gemini-2-5-pro-jun-2025` (0.9) |
| `Gemini Pro (Dev API)` | 4 |  | `gemini-3-pro` (0.75) |
| `Gemma 1.1 2B IT` | 4 |  | `gemma-3-12b` (0.91), `gemma-3-1b` (0.86), `gemma-2-9b` (0.86) |
| `Gemma 1.1 7B IT` | 4 |  | `gemma-3-1b` (0.86), `gemma-4-31b-it` (0.82), `gemma-3-27b` (0.82) |
| `Gemma 2 2B IT` | 4 |  | `gemma-2-27b` (0.95), `gemma-2-9b` (0.9), `gemma-3-27b` (0.86) |
| `Gemma 2 9B IT SimPO` | 4 |  | `gemma-2-9b` (0.8) |
| `Gemma 2B IT` | 4 |  | `gemma-2-9b` (0.95), `gemma-3-27b` (0.9), `gemma-3-12b` (0.9) |
| `Gemma 3n E4B IT` | 4 |  | `gemma-3-4b` (0.91), `gemma-3-1b` (0.82), `gemma-4-31b-it` (0.78) |
| `Gemma 4 31B` | 4 |  | `gemma-3-1b` (0.94), `gemma-4-31b-it` (0.9), `gemma-3-12b` (0.89) |
| `Gemma 7B IT` | 4 |  | `gemma-3-27b` (0.9), `gemma-2-27b` (0.9), `gemma-7b` (0.88) |
| `GLM-4-Plus` | 4 |  | none |
| `GLM-4-Plus (0111)` | 4 |  | none |
| `GLM-4.5V` | 4 |  | `glm-4-5` (0.91), `glm-5` (0.8), `glm-4` (0.8) |
| `GLM-4.6V` | 4 |  | `glm-4-6` (0.91), `glm-4` (0.8) |
| `GPT-4 Turbo Preview (0125)` | 4 |  | `gpt-4-turbo-nov-2023` (0.84) |
| `GPT-4 Turbo Preview (1106)` | 4 |  | `gpt-4-turbo-nov-2023` (0.79) |
| `GPT-5.2 Chat (20260210)` | 4 | `gpt-5-2` | none |
| `GPT-5.3 Chat` | 4 |  | `gpt-5` (0.94) |
| `GPT-5.3-Codex (Codex Harness)` | 4 | `gpt-5-3-codex` | none |
| `GPT-5.4 (High, Codex Harness)` | 4 | `gpt-5-4` | none |
| `GPT-5.4 (Medium, Codex Harness)` | 4 | `gpt-5-4` | none |
| `GPT-5.5 (Codex Harness)` | 4 | `gpt-5-5` | none |
| `GPT-5.5 (High, Codex Harness)` | 4 | `gpt-5-5` | none |
| `GPT-5.5 (xHigh, Codex Harness)` | 4 | `gpt-5-5` | none |
| `GPT-5.6 Luna (xHigh, Codex Harness)` | 4 | `gpt-5-6-luna` | none |
| `GPT-5.6 Sol (xHigh, Codex Harness)` | 4 | `gpt-5-6-sol` | none |
| `GPT-5.6 Terra (xHigh, Codex Harness)` | 4 | `gpt-5-6-terra` | none |
| `GPT4All 13B Snoozy` | 4 |  | none |
| `Granite 3.0 2B Instruct` | 4 |  | none |
| `Granite 3.0 8B Instruct` | 4 |  | none |
| `Granite 3.1 2B Instruct` | 4 |  | none |
| `Granite 3.1 8B Instruct` | 4 |  | none |
| `Granite 4.1 8B` | 4 |  | `granite-4-0-1b` (0.91), `granite-4-1-30b` (0.87) |
| `Granite 4.2 30B` | 4 |  | `granite-4-1-30b` (0.92), `granite-4-0-1b` (0.87) |
| `Granite 4.2 3B` | 4 |  | `granite-4-1-30b` (0.87), `granite-4-0-1b` (0.82), `granite-4-0-350m` (0.75) |
| `Granite 4.2 8B` | 4 |  | `granite-4-0-1b` (0.82), `granite-4-1-30b` (0.78) |
| `Granite-4.0-H-Small` | 4 |  | none |
| `Grok 2 (2024-08-13)` | 4 |  | `grok-2-aug-2024` (0.82) |
| `Grok 2 mini (2024-08-13)` | 4 | `grok-2-mini` | `grok-2-mini` (0.87) |
| `Grok 3 Mini Beta` | 4 | `grok-3-mini` | `grok-3-mini` (0.9), `grok-3` (0.82), `grok-4-3-beta` (0.78) |
| `Grok 3 Preview (02-24)` | 4 | `grok-3` | none |
| `Grok 4 Fast (Non-Reasoning)` | 4 | `grok-4-fast` | `grok-4-1-fast` (0.98) |
| `Grok 4 Fast (Reasoning)` | 4 | `grok-4-fast` | `grok-4-1-fast` (0.97) |
| `Grok 4.1 (Thinking)` | 4 | `grok-4-1` | `grok-4-3-beta` (0.87) |
| `Grok 4.20 Beta (Reasoning, 0309)` | 4 | `grok-4-20` | none |
| `Grok 4.20 Beta 1` | 4 |  | `grok-4-3-beta` (0.82), `grok-3` (0.76) |
| `Grok 4.20 Multi-Agent Beta (0309)` | 4 |  | none |
| `Grok 4.3` | 4 | `grok-4-3-beta` | `grok-4` (0.91), `grok-3` (0.91), `grok-4-7` (0.83) |
| `Guanaco 33B` | 4 |  | none |
| `Hunyuan Large (2025-02-10)` | 4 |  | none |
| `Hunyuan Large Vision` | 4 |  | none |
| `Hunyuan Standard (2025-02-10)` | 4 |  | none |
| `Hunyuan Standard 256K` | 4 |  | none |
| `Hunyuan T1 (20250711)` | 4 |  | none |
| `Hunyuan Turbo (0110)` | 4 |  | none |
| `Hunyuan TurboS (20250226)` | 4 |  | none |
| `Hunyuan TurboS (20250416)` | 4 |  | none |
| `Hunyuan Vision 1.5 Thinking` | 4 |  | none |
| `Hy3` | 4 |  | none |
| `Hy3 preview` | 4 |  | none |
| `Hy4` | 4 |  | none |
| `Hy4 Flash` | 4 |  | none |
| `Hy4 preview` | 4 |  | none |
| `INTELLECT-3` | 4 |  | `intellect-1` (0.9), `intellect-math` (0.78) |
| `InternLM2.5 20B Chat` | 4 |  | `internlm-20b` (0.79), `internlm-chat-20b` (0.75) |
| `Jamba 1.5 Large` | 4 |  | none |
| `Jamba 1.5 Mini` | 4 |  | none |
| `KAT-Coder-Pro V1` | 4 |  | none |
| `Kimi K2 Preview (0711)` | 4 |  | `kimi-k2-jul-2025` (0.76) |
| `Kimi K2 Preview (0905)` | 4 |  | `kimi-k2-jul-2025` (0.76) |
| `Kimi K2.5 (Thinking)` | 4 | `kimi-k2-5` | `kimi-k2-thinking` (0.97) |
| `Kimi K3.2 Flash (Max)` | 4 |  | `kimi-k3` (0.75) |
| `Koala 13B` | 4 |  | none |
| `Ling-flash-2.0` | 4 |  | none |
| `Llama 2 70B SteerLM Chat` | 4 |  | `llama-2-70b` (0.79), `llama-2-7b` (0.75) |
| `Llama 3 70B Instruct` | 4 | `llama-3-70b` | `llama-3-3-70b` (0.97), `llama-3-1-70b` (0.97), `llama-3-70b` (0.89) |
| `Llama 3 8B Instruct` | 4 | `llama-3-8b` | `llama-3-1-8b` (0.97), `llama-3-2-3b` (0.91), `llama-3-2-1b` (0.91) |
| `Llama 3.1 405B Instruct (BF16)` | 4 |  | `llama-3-1-8b` (0.9), `llama-3-1-70b` (0.83), `llama-3-2-1b` (0.8) |
| `Llama 3.1 405B Instruct (FP8)` | 4 |  | `llama-3-1-8b` (0.93), `llama-3-1-70b` (0.85), `llama-3-2-1b` (0.82) |
| `Llama 3.1 Nemotron 51B Instruct` | 4 |  | `llama-3-1-nemotron-70b-instruct` (0.92), `llama-3-1-8b` (0.76) |
| `Llama 3.1 Nemotron Ultra 253B v1` | 4 |  | none |
| `Llama 3.1 Tulu 3 70B` | 4 |  | `tulu-3-t-lu-3-70b` (0.91), `llama-3-3-70b` (0.8), `llama-3-1-70b` (0.8) |
| `Llama 3.1 Tulu 3 8B` | 4 |  | `tulu-3-t-lu-3-70b` (0.81), `llama-3-1-8b` (0.78) |
| `Llama 3.3 Nemotron Super 49B v1` | 4 |  | none |
| `Llama 3.3 Nemotron Super 49B v1.5` | 4 |  | none |
| `LongCat-Flash-Chat` | 4 |  | none |
| `LongCat-Flash-Chat Exp (2602)` | 4 |  | none |
| `MAI-Code-2.1` | 4 |  | none |
| `Mercury` | 4 |  | `mercury-2` (0.93), `mercury-2-5` (0.88) |
| `MiMo-V2-Flash (Non-Thinking)` | 4 | `mimo-v2-flash` | none |
| `MiMo-V2-Flash (Thinking)` | 4 | `mimo-v2-flash` | none |
| `MiMo-V2-Omni` | 4 |  | none |
| `MiniMax-M1` | 4 |  | `minimax-m2-1` (0.95), `minimax-m3` (0.89), `minimax-m2` (0.89) |
| `MiniMax-M2.1 Preview` | 4 | `minimax-m2-1` | none |
| `MiniMax-M3.1-Flash` | 4 |  | `minimax-m3` (0.75) |
| `MiniMax-M4` | 4 |  | `minimax-m3` (0.89), `minimax-m2` (0.89), `minimax-m2-7` (0.84) |
| `Mistral 5 Flash (max)` | 4 | `mistral-5-flash-preview` | `mistral-5-flash-preview` (0.97), `mistral-5-nano-preview` (0.75) |
| `Mistral 5 Nano (max)` | 4 | `mistral-5-nano-preview` | `mistral-5-nano-preview` (0.97), `mistral-5-flash-preview` (0.75) |
| `Mistral 7B Instruct` | 4 |  | `mistral-7b-v0-3` (0.92), `mistral-7b-v0-2` (0.92), `mistral-7b-v0-1` (0.92) |
| `Mistral Large 2 (2407)` | 4 |  | `mistral-large-2-jul-2024` (0.97), `mistral-large` (0.91), `mistral-large-4` (0.87) |
| `Mistral Medium 3 (2505)` | 4 | `mistral-medium-3` | `mistral-medium-3` (0.97), `mistral-medium-3-1` (0.91), `mistral-medium-3-5` (0.91) |
| `Mistral Medium 3.1 (2508)` | 4 | `mistral-medium-3-1` | `mistral-medium-3-1` (0.94), `mistral-medium-3` (0.89), `mistral-medium` (0.89) |
| `Mistral Small 24B Instruct (2501)` | 4 |  | `mistral-7b-v0-1` (0.77) |
| `Mistral Small 3.1 24B Instruct (2503)` | 4 |  | `mistral-small-3-1` (0.77) |
| `Molmo 2 8B` | 4 |  | none |
| `MPT 30B Chat` | 4 | `mpt-30b` | `mpt-30b` (0.75) |
| `MPT 7B Chat` | 4 | `mpt-7b` | `mm1-7b-chat` (0.78) |
| `Muse Spark Open (Max)` | 4 | `muse-spark-open` | `muse-spark-open` (0.9), `muse-spark-1-3` (0.8) |
| `Muse Wonder Full (Max)` | 4 |  | `muse-wonder` (0.87) |
| `Nous Hermes 2 Mixtral 8x7B DPO` | 4 |  | none |
| `NVIDIA-Nemotron-3-Nano-30B-A3B (BF16)` | 4 |  | none |
| `NVIDIA-Nemotron-3-Super-120B-A12B` | 4 |  | none |
| `NVIDIA-Nemotron-3-Ultra-550B-A55B (NVFP4)` | 4 |  | none |
| `NVIDIA-Nemotron-3.5-Lightning-30B-A3B (NVFP4)` | 4 |  | none |
| `NVIDIA-Nemotron-3.5-Super-VL-120B-A12B (NVFP4)` | 4 |  | none |
| `o1 (2024-12-17)` | 4 |  | `o1` (0.87) |
| `o3 (2025-04-16)` | 4 | `o3` | `o3` (0.87) |
| `o4-mini (2025-04-16)` | 4 | `o4-mini` | `o4-mini` (0.9), `gpt-4-1-mini` (0.77), `codex-mini-2025-05-16` (0.77) |
| `OLMo 2 32B Instruct (0325)` | 4 |  | `olmo-2-furious-13b` (0.75) |
| `Olmo 3 32B Think` | 4 |  | none |
| `Olmo 3.1 32B Instruct` | 4 |  | `olmo-2-furious-13b` (0.81), `llama-3-2-3b` (0.76), `llama-3-2-1b` (0.76) |
| `Olmo 3.1 32B Think` | 4 |  | none |
| `OLMo 7B Instruct` | 4 |  | `mpt-7b` (0.81), `olmo-2-furious-13b` (0.76), `llama-3-3-70b` (0.75) |
| `OpenAssistant Pythia 12B` | 4 |  | none |
| `OpenChat 3.5` | 4 |  | none |
| `OpenChat 3.5 (0106)` | 4 |  | none |
| `OpenHermes 2.5 Mistral 7B` | 4 |  | `mistral-7b-v0-3` (0.76) |
| `PaLM 2` | 4 |  | `palm-2-s` (0.91), `palm-2-m` (0.91), `palm-2-l` (0.91) |
| `Phi-3 Medium 4K Instruct` | 4 |  | `phi-3-medium-14b` (0.9), `phi-3-mini-3-8b` (0.84), `phi-3-5-moe` (0.78) |
| `Phi-3 Mini 4K Instruct (June 2024)` | 4 |  | `phi-3-mini-3-8b` (0.82) |
| `Qwen-Max (0919)` | 4 |  | `qwen3-8-max-0902` (0.75) |
| `Qwen-Plus (0125)` | 4 |  | `qwen-plus-jan-2025` (0.86), `qwen-plus-apr-2025` (0.81) |
| `Qwen1.5-4B-Chat` | 4 |  | `qwen1-5-14b` (0.96), `qwen-14b` (0.96), `qwen1-5-7b` (0.92) |
| `Qwen2.5-Plus (1127)` | 4 |  | `qwen-3-5-plus-hosted-397b-a17b` (0.75) |
| `Qwen3-235B-A22B (Non-Thinking)` | 4 |  | `qwen3-235b-a22b-thinking-jul-2025` (0.86), `qwen-3-8-27b` (0.79) |
| `Qwen3-Max-Preview` | 4 | `qwen3-max` | `qwen-3-6-max-preview` (0.97) |
| `Qwen3-Next-80B-A3B-Thinking` | 4 | `qwen3-next-80b-a3b-instruct` | `qwen3-30b-a3b-thinking-jul-2025` (0.78) |
| `Qwen3-VL-235B-A22B-Instruct` | 4 |  | `qwen3-235b-a22b-instruct-jul-2025` (0.88), `qwen2-5-72b` (0.8), `qwen2-5-32b` (0.75) |
| `Qwen3-VL-235B-A22B-Thinking` | 4 |  | `qwen3-235b-a22b-thinking-jul-2025` (0.88) |
| `Qwen3.5-Max-Preview` | 4 |  | `qwen-3-6-max-preview` (0.94) |
| `Qwen3.7-Max (20260517)` | 4 | `qwen3-7-max` | `qwen2-5-max` (0.75) |
| `Qwen3.7-Max-Preview` | 4 | `qwen3-7-max` | `qwen-3-6-max-preview` (0.94) |
| `Qwen3.8-Flash-Next` | 4 |  | `qwen3-8-flash` (0.85), `qwen3-7-flash` (0.8), `qwen-3-6-flash` (0.8) |
| `Reka Core (20240904)` | 4 |  | none |
| `Reka Flash (20240904)` | 4 |  | none |
| `Reka Flash 21B (20240226)` | 4 |  | none |
| `Reka Flash 21B (Online, 20240226)` | 4 |  | none |
| `Ring-flash-2.0` | 4 |  | none |
| `RWKV-4 Raven 14B` | 4 |  | none |
| `Seed-2.2-turbo` | 4 |  | none |
| `Seed2.1 Pro Preview` | 4 |  | none |
| `SmolLM2 1.7B Instruct` | 4 |  | `llama-3-2-1b` (0.8), `llama-3-1-70b` (0.78) |
| `Snowflake Arctic Instruct` | 4 |  | none |
| `SOLAR 10.7B Instruct v1.0` | 4 |  | none |
| `Solar Pro 4` | 4 |  | `solar-pro-3` (0.89), `sonar` (0.82) |
| `Spark-X2.6` | 4 |  | none |
| `Starling LM 7B Alpha` | 4 |  | none |
| `Starling LM 7B Beta` | 4 |  | none |
| `Step-1o Turbo (202506)` | 4 |  | none |
| `Step-2 16K Exp (202412)` | 4 |  | none |
| `Step-3` | 4 |  | none |
| `StripedHyena Nous 7B` | 4 |  | none |
| `Trinity Large Preview` | 4 | `trinity-large-thinking` | none |
| `Tulu 2 DPO 70B` | 4 |  | none |
| `U2 Flash` | 4 |  | none |
| `Vicuna 13B` | 4 |  | `vicuna-13b-v1-3` (0.86), `vicuna-13b-v1-1` (0.86) |
| `Vicuna 33B` | 4 |  | `vicuna-13b-v1-3` (0.76), `vicuna-13b-v1-1` (0.76) |
| `Vicuna 7B` | 4 |  | none |
| `WizardLM 13B` | 4 |  | none |
| `WizardLM 70B` | 4 |  | none |
| `Zephyr 7B Alpha` | 4 |  | none |
| `Zephyr 7B Beta` | 4 |  | none |
| `Zephyr ORPO 141B A35B v0.1` | 4 |  | none |

## openrouter (32)

| Source name | Best tier on page | Variant of | Fuzzy suggestions (model_id, similarity) |
|---|---:|---|---|
| `deepseek/deepseek-v4-flash-vision-exp` | 1 |  | `deepseek-v4-flash` (0.84), `deepseek-v4-1-flash` (0.82), `deepseek-v4-flash-0731` (0.77) |
| `google/gemma-4-26b-a4b-it` | 1 |  | `gemma-4-26b-a4b` (0.92), `gemma-3-4b` (0.75), `gemma-2-9b` (0.75) |
| `inclusionai/ling-3.0-flash` | 1 |  | none |
| `inclusionai/ling-3.0-flash-vl` | 1 |  | none |
| `inclusionai/ling-3.1-flash` | 1 |  | none |
| `meta/muse-glimmer-30b` | 1 |  | `muse-glimmer` (0.88), `muse-glimmer-1-5` (0.85) |
| `minimax/minimax-m3.1-flash` | 1 |  | `minimax-m3` (0.75) |
| `nvidia/nemotron-3.5-super-vl` | 1 |  | `nemotron-3-super` (0.9) |
| `openai/gpt-5.6-luna-pro` | 1 |  | `gpt-5-6-luna` (0.86), `gpt-6-luna` (0.8) |
| `openai/gpt-5.6-sol-pro` | 1 |  | `gpt-5-6-sol` (0.88), `gpt-6-sol` (0.78), `gpt-5-pro` (0.78) |
| `openai/gpt-6-astra-pro` | 1 |  | `gpt-6-astra` (0.89), `gpt-6-2-astra` (0.86), `gpt-6-3-astra` (0.82) |
| `openai/gpt-6-luna-pro` | 1 |  | `gpt-6-luna` (0.84), `gpt-5-6-luna` (0.8) |
| `qwen/qwen3.8-2.4t-a95b` | 1 |  | none |
| `reflection/beam-1.0-501b-a23b` | 1 |  | none |
| `tencent/hy4-preview` | 1 |  | none |
| `z-ai/glm-5.3-flashx` | 1 |  | `glm-5-3-flash` (0.95), `glm-4-7-flash` (0.76) |
| `google/gemini-nano-banana-2.1` | 2 |  | none |
| `ibm-granite/granite-4.2-8b` | 2 |  | `granite-4-0-1b` (0.82), `granite-4-1-30b` (0.78) |
| `inclusionai/ling-3.0-flash-fin` | 2 |  | none |
| `nvidia/nemotron-3.5-lightning` | 2 |  | none |
| `upstage/solar-pro4` | 2 |  | `solar-pro-3` (0.89), `sonar` (0.82) |
| `z-ai/glm-4.6v` | 2 |  | `glm-4-6` (0.91), `glm-4` (0.8) |
| `deepseek/deepseek-chat-v3.1` | 3 |  | `deepseek-v3-2` (0.89), `deepseek-v3-1` (0.85), `deepseek-v3` (0.8) |
| `google/gemini-2.5-flash-lite` | 3 |  | `gemini-3-5-flash-lite` (0.94), `gemini-2-0-flash-lite` (0.94), `gemini-3-1-flash-lite` (0.88) |
| `nvidia/nemotron-3-nano-30b-a3b` | 3 |  | none |
| `openai/gpt-4o` | 3 |  | `gpt-5-4` (0.8), `gpt-4v` (0.8), `gpt-4-5` (0.8) |
| `qwen/qwen3-235b-a22b-2507` | 3 |  | `qwen3-235b-a22b` (0.87), `qwen3-235b-a22b-thinking-jul-2025` (0.81), `qwen3-235b-a22b-instruct-jul-2025` (0.81) |
| `qwen/qwen3-coder` | 3 |  | `qwen3-coder-plus` (0.83), `qwen3-coder-next` (0.83), `qwen2-5-coder-7b` (0.78) |
| `qwen/qwen3-vl-235b-a22b-instruct` | 3 |  | `qwen3-235b-a22b-instruct-jul-2025` (0.88), `qwen2-5-72b` (0.8), `qwen2-5-32b` (0.75) |
| `qwen/qwen3-vl-30b-a3b-instruct` | 3 |  | `qwen3-30b-a3b-instruct-jul-2025` (0.86), `qwen3-next-80b-a3b-instruct` (0.82), `qwen2-vl-7b-instruct` (0.79) |
| `amazon/nova-micro-v1` | 4 |  | `amazon-nova-micro` (0.79) |
| `qwen/qwen3-vl-8b-instruct` | 4 |  | `qwen2-vl-7b-instruct` (0.88), `qwen2-vl-72b-instruct` (0.86), `qwen2-5-3b` (0.85) |
